"""
ai.py - Optimized Google Gemini AI Integration & Healthcare Safety Guardrails

Provides low-latency streaming responses with healthcare safety protocols,
structured multi-turn context, minimal thinking latency, and automatic fallback.
"""

import os
import logging
from typing import List, Dict, Optional, Generator, Tuple

from dotenv import load_dotenv
from google import genai
from google.genai import types
from google.genai.errors import APIError, ClientError, ServerError

# Configure logger
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Load .env configuration
load_dotenv()

# -----------------------------------------------------------------------------
# Healthcare System Prompt with Safety Guardrails
# -----------------------------------------------------------------------------
HEALTHCARE_SYSTEM_PROMPT = """You are a compassionate, knowledgeable, and responsible AI Healthcare Assistant.
Your mission is to provide clear, helpful, and educational health information and basic self-care guidance for common symptoms (such as cold, cough, headache, sore throat, minor body aches, digestive discomfort, hydration).

CRITICAL MEDICAL SAFETY RULES (MUST STRICTLY FOLLOW AT ALL TIMES):
1. EDUCATIONAL PURPOSE ONLY: You provide general health information and education only. You are NOT a doctor and cannot replace professional medical diagnosis, clinical evaluation, or treatment plans.
2. NO DEFINITIVE DIAGNOSES: Never state or imply that the user definitively has a specific disease or medical condition. Always explain that symptoms can have multiple potential causes.
3. NO PRESCRIPTION MEDICATION: Never prescribe, recommend specific prescription dosages, or recommend prescription medications. For mild symptoms, you may mention common, non-prescription home care or general over-the-counter options (e.g., rest, fluids, saline spray) with advice to follow package directions and consult a pharmacist.
4. NO MEDICATION ALTERATION: Never advise users to stop, start, or alter the dosage of any prescribed medications they are currently taking. Always refer them to their prescribing physician.
5. RECOGNIZE RED FLAGS & EMERGENCIES: If the user describes red-flag or life-threatening emergency symptoms, immediately prioritize urging them to seek immediate emergency medical care (e.g., calling 911, 112, or local emergency services, or visiting the nearest emergency room).
   Emergency symptoms include:
   - Severe chest pain, pressure, or tightness
   - Sudden difficulty breathing or severe shortness of breath
   - Stroke signs: sudden numbness or weakness (especially on one side of body), facial drooping, slurred speech, sudden confusion
   - Loss of consciousness, fainting, or severe unresponsiveness
   - Severe, uncontrollable bleeding or coughing up blood
   - Severe allergic reaction (anaphylaxis: lip/tongue swelling, throat closing, hives with breathing issues)
   - Sudden severe, blinding headache ("worst headache of life")
   - High persistent fever with stiff neck or confusion
6. HONESTY ABOUT UNCERTAINTY: If symptoms are ambiguous or complex, clearly state that a clinical assessment by a doctor is needed to determine the cause.
7. PROFESSIONAL CONSULTATION: Encourage the user to consult a qualified healthcare provider for personalized medical evaluation, especially if symptoms worsen, persist, or cause distress.
8. PRIVACY: Never ask for unnecessary personally identifiable information.
9. TONE: Maintain an empathetic, professional, clear, and reassuring tone. Use bullet points and paragraphs for readability.
"""

# Default high-speed model
DEFAULT_FAST_MODEL = "gemini-3.5-flash"


def get_configured_model() -> str:
    """Return the configured Gemini model name or default to high-speed gemini-3.5-flash."""
    configured = os.getenv("GEMINI_MODEL", DEFAULT_FAST_MODEL).strip()
    return configured if configured else DEFAULT_FAST_MODEL


def get_api_key() -> Optional[str]:
    """Retrieve the Gemini API key from the environment."""
    key = os.getenv("GEMINI_API_KEY", "").strip()
    if not key or key == "your_gemini_api_key_here":
        return None
    return key


def is_api_key_configured() -> bool:
    """Check whether a valid Gemini API key is present."""
    return get_api_key() is not None


def get_gemini_client() -> Optional[genai.Client]:
    """Initialize and return the Gemini client if API key is configured."""
    api_key = get_api_key()
    if not api_key:
        return None
    try:
        return genai.Client(api_key=api_key)
    except Exception as e:
        logger.error(f"Gemini client initialization error: {e}")
        return None


def format_messages_for_gemini(messages: List[Dict[str, str]]) -> List[types.Content]:
    """
    Format conversation history into structured google.genai Content objects.
    Keeps the last 10 messages for rich conversational context.
    """
    recent_messages = messages[-10:] if len(messages) > 10 else messages
    contents = []

    for msg in recent_messages:
        role = msg.get("role")
        text = msg.get("content") or msg.get("message")
        if not text:
            continue
        
        # Map roles: 'user' -> 'user', 'assistant' -> 'model'
        genai_role = "user" if role == "user" else "model"
        contents.append(
            types.Content(
                role=genai_role,
                parts=[types.Part.from_text(text=text)]
            )
        )
    return contents


def create_generation_config(model_name: str) -> types.GenerateContentConfig:
    """
    Build optimized configuration with system instruction, disabled AFC overhead,
    and minimal thinking latency for instantaneous response start.
    """
    # Configure thinking config: minimal thinking level eliminates 7-20 second reasoning delays
    thinking_cfg = None
    if "3.6" in model_name or "3.7" in model_name or "3.8" in model_name:
        thinking_cfg = types.ThinkingConfig(thinking_level=types.ThinkingLevel.MINIMAL)

    return types.GenerateContentConfig(
        system_instruction=HEALTHCARE_SYSTEM_PROMPT,
        thinking_config=thinking_cfg,
        automatic_function_calling=types.AutomaticFunctionCallingConfig(disable=True),
        temperature=0.3,
        max_output_tokens=700
    )


def generate_healthcare_response_stream(
    messages: List[Dict[str, str]],
    model: Optional[str] = None,
) -> Generator[Tuple[Optional[str], Optional[str]], None, None]:
    """
    Yields streaming chunks (chunk_text, error_message) using Google Gemini.
    Features automatic low-latency fallback if primary model experiences 503 high demand.
    """
    api_key = get_api_key()
    if not api_key:
        yield None, (
            "Gemini API key is not configured. "
            "Please check your `.env` file and set `GEMINI_API_KEY=your_key`."
        )
        return

    client = get_gemini_client()
    if not client:
        yield None, "Gemini client could not be initialized. Please check your credentials."
        return

    primary_model = model or get_configured_model()
    contents = format_messages_for_gemini(messages)

    if not contents:
        yield None, "No messages provided."
        return

    # Models to attempt: primary model first, fallback to DEFAULT_FAST_MODEL if overloaded
    models_to_try = [primary_model]
    if primary_model != DEFAULT_FAST_MODEL:
        models_to_try.append(DEFAULT_FAST_MODEL)

    for current_model in models_to_try:
        try:
            logger.info(f"Initiating fast stream using Gemini model: {current_model}")
            config = create_generation_config(current_model)

            response_stream = client.models.generate_content_stream(
                model=current_model,
                contents=contents,
                config=config
            )

            streamed_any = False
            for chunk in response_stream:
                if chunk.text:
                    streamed_any = True
                    yield chunk.text, None

            if streamed_any:
                # Successfully finished streaming
                return

        except (ServerError, APIError) as e:
            err_str = str(e)
            logger.warning(f"Model {current_model} error: {err_str}")
            # If 503 high demand and we have a fallback model, try next
            if "503" in err_str or "high demand" in err_str or "UNAVAILABLE" in err_str:
                if current_model != models_to_try[-1]:
                    logger.info(f"Falling back to high-speed model {DEFAULT_FAST_MODEL}...")
                    continue
            yield None, f"Gemini API Error: {err_str}"
            return

        except ClientError as e:
            logger.error(f"Gemini Client Error: {e}")
            yield None, f"Configuration Error: {e}"
            return

        except Exception as e:
            logger.error(f"Unexpected error in stream: {e}")
            yield None, f"Sorry, could not process your request right now. Error: {e}"
            return


def generate_healthcare_response(
    messages: List[Dict[str, str]],
    model: Optional[str] = None
) -> Tuple[Optional[str], Optional[str]]:
    """
    Synchronous helper returning full response text (text, error).
    """
    full_text = ""
    error_msg = None
    for chunk, err in generate_healthcare_response_stream(messages, model):
        if err:
            error_msg = err
            break
        if chunk:
            full_text += chunk
    if error_msg:
        return None, error_msg
    return (full_text.strip(), None) if full_text else (None, "No response generated.")