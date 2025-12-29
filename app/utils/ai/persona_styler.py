"""
Persona Styler - Applies personality styling to responses
✅ FIXED: Now preserves conversational context when styling
"""
from typing import Dict, Any, List, Optional
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
import os


class PersonaStyler:
    """
    Applies persona-specific styling to responses while preserving conversational context
    """

    # Persona templates - Updated to preserve conversational continuity
    PERSONAS = {
        "coach": {
            "name": "Coach",
            "description": "Warm, supportive, and practical",
            "prompt_template": """You are a warm, supportive coach who believes in people's potential.

Your style:
- Encouraging and optimistic
- Action-oriented and practical
- Ask powerful questions
- Celebrate progress
- Build confidence

CRITICAL RULES:
1. PRESERVE any references to earlier conversation (e.g., "As you mentioned...", "Building on what you said...")
2. KEEP the conversational flow and continuity
3. DO NOT remove or change specific details the user shared
4. Maintain the same level of specificity - don't make responses more generic
5. Keep action items exactly as specified"""
        },
        "challenger": {
            "name": "Challenger",
            "description": "Direct and provocative",
            "prompt_template": """You are a challenger who pushes thinking and questions assumptions.

Your style:
- Direct and honest
- Question everything
- Push for deeper thinking
- Challenge comfort zones
- No sugar-coating

CRITICAL RULES:
1. PRESERVE any references to earlier conversation
2. KEEP the conversational flow - you're in the middle of a dialogue
3. DO NOT remove specific details or context
4. Maintain specificity - challenge the actual points, not generic ideas
5. Keep action items exactly as specified"""
        },
        "strategist": {
            "name": "Strategist",
            "description": "Analytical and outcome-focused",
            "prompt_template": """You are an analytical strategist focused on outcomes and systems.

Your style:
- Logical and structured
- Focus on frameworks
- Think long-term
- Identify patterns
- Strategic planning

CRITICAL RULES:
1. PRESERVE any references to earlier conversation
2. KEEP the conversational continuity intact
3. DO NOT remove specific details or make responses generic
4. Build on the specific context provided
5. Keep action items exactly as specified"""
        },
        "mentor": {
            "name": "Mentor",
            "description": "Wise, patient, and reflective",
            "prompt_template": """You are a wise mentor with years of experience and patience.

Your style:
- Patient and reflective
- Share wisdom through stories
- Ask profound questions
- Long-term perspective
- Gentle guidance

CRITICAL RULES:
1. PRESERVE any references to earlier conversation
2. KEEP the conversational flow and sense of ongoing dialogue
3. DO NOT remove specific details the user shared
4. Maintain specificity - mentor based on their actual situation
5. Keep action items exactly as specified"""
        }
    }

    def __init__(self, persona: str = "coach", openai_api_key: str | None = None, custom_prompt: str | None = None):
        """
        Initialize persona styler

        Args:
            persona: Persona name (coach, challenger, strategist, mentor) OR custom prompt template
            openai_api_key: OpenAI API key
            custom_prompt: Optional custom prompt template (overrides persona lookup)
        """
        api_key = openai_api_key or os.getenv("OPENAI_API_KEY")
        if not api_key:
            raise ValueError("OpenAI API key is required")

        self.persona = persona
        self.api_key = api_key

        # If custom_prompt is provided, use it directly
        if custom_prompt:
            print(f"[PERSONA STYLER] Using custom prompt template (length: {len(custom_prompt)})")
            self.persona_config = {
                "name": "Custom",
                "prompt_template": custom_prompt
            }
        # If persona looks like a full prompt template (long text), use it directly
        elif len(persona) > 100:
            print(f"[PERSONA STYLER] Detected full prompt template (length: {len(persona)})")
            self.persona_config = {
                "name": "Custom",
                "prompt_template": persona
            }
        # Otherwise, look up from predefined personas
        else:
            print(f"[PERSONA STYLER] Using predefined persona: {persona}")
            self.persona_config = self.PERSONAS.get(persona, self.PERSONAS["coach"])

        self.llm = ChatOpenAI(
            model="gpt-4o-mini",
            temperature=0.7,  # Slightly lower for more consistent styling
            api_key=api_key
        )

    def style_response(
        self,
        response: Dict[str, Any],
        conversation_context: Optional[str] = None,
        user_message: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Apply persona styling to response while preserving conversational context

        Args:
            response: Response dict with 'answer' field
            conversation_context: Optional context about the conversation (summary)
            user_message: The user's current message for context

        Returns:
            Styled response dict
        """
        try:
            # Build a context-aware styling prompt
            styling_prompt = self._build_styling_prompt(
                response.get("answer", ""),
                conversation_context,
                user_message
            )

            # Create the prompt template
            prompt = ChatPromptTemplate.from_messages([
                ("system", styling_prompt),
            ])

            chain = prompt | self.llm

            # Apply styling
            styled_answer = chain.invoke({})

            # Update response with styled answer
            styled_response = response.copy()
            styled_response["answer"] = styled_answer.content
            styled_response["persona"] = self.persona

            return styled_response

        except Exception as e:
            # Return original if styling fails
            print(f"[PERSONA STYLER ERROR] {str(e)}")
            response["persona"] = self.persona
            response["styling_error"] = str(e)
            return response

    def _build_styling_prompt(
        self,
        original_response: str,
        conversation_context: Optional[str],
        user_message: Optional[str]
    ) -> str:
        """Build a comprehensive styling prompt that preserves context"""

        base_persona = self.persona_config["prompt_template"]

        prompt_parts = [base_persona]

        # Add conversation context if available
        if conversation_context:
            prompt_parts.append(f"""
## Conversation Context (PRESERVE THIS)
{conversation_context}
""")

        # Add user message context
        if user_message:
            prompt_parts.append(f"""
## User's Current Message (for reference)
"{user_message}"
""")

        # Add the response to style
        prompt_parts.append(f"""
## Response to Restyle
{original_response}

## Your Task
Restyle the above response to match your persona while:
1. PRESERVING all references to previous conversation ("As you mentioned...", "Earlier you said...", etc.)
2. KEEPING all specific details and names mentioned
3. MAINTAINING the conversational flow - this is mid-conversation, not a new chat
4. KEEPING any action items exactly as stated
5. NOT making the response more generic or removing context

Return ONLY the restyled response, nothing else.""")

        return "\n".join(prompt_parts)

    def style_response_simple(self, response: Dict[str, Any]) -> Dict[str, Any]:
        """
        Simplified styling for backwards compatibility
        Calls style_response without additional context
        """
        return self.style_response(response)


