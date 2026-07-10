import os
from typing import List, Dict, Any, Generator
from google import genai
from google.genai import types
from src.engine import SquashSummary

class GeminiClient:
    def __init__(self):
        # The official google-genai SDK automatically pulls the GEMINI_API_KEY env variable.
        # We enforce using the standard fast coding model: gemini-2.5-flash
        self.client = genai.Client()
        self.model_name = "gemini-3.1-flash-lite" #"gemini-2.5-flash"

    def _convert_to_sdk_contents(self, history: List[Dict[str, Any]]) -> List[types.Content]:
        """
        Helper method to map our clean serializable state dictionaries 
        into the structured types.Content objects expected by the SDK.
        """
        sdk_contents = []
        for msg in history:
            # Enforce roles map cleanly to what the API accepts ('user' or 'model')
            role = msg["role"]
            if role not in ["user", "model"]:
                role = "model"  # Treat system/summary updates as model-instantiated text
                
            sdk_contents.append(
                types.Content(
                    role=role,
                    parts=[types.Part.from_text(text=part) for part in msg["parts"]]
                )
            )
        return sdk_contents

    def stream_chat(self, history: List[Dict[str, Any]]) -> Generator[str, None, None]:
        """
        Takes the active history array (whether main trunk or active branch),
        sends it to Gemini, and yields a stream of text updates to feed the UI.
        """
        contents = self._convert_to_sdk_contents(history)
        
        # Request a stream from the models service
        response_stream = self.client.models.generate_content_stream(
            model=self.model_name,
            contents=contents
        )
        
        for chunk in response_stream:
            if chunk.text:
                yield chunk.text

    def generate_squash_summary(self, branch_delta: List[Dict[str, Any]]) -> SquashSummary:
        """
        Gathers the dirty debugging messages, sends them to Gemini with a systemic
        instruction block, and forces a structured JSON compliance matching our Pydantic schema.
        """
        if not branch_delta:
            return SquashSummary(
                summary="Empty branch merged.",
                root_cause="No operations performed.",
                resolution="N/A",
                latest_working_code="# No code generated."
            )

        # Build a distinct request trace containing our operational delta history
        delta_contents = self._convert_to_sdk_contents(branch_delta)
        
        system_instruction = (
            "You are an advanced Git-like AI commit manager. Your sole job is to review a messy, "
            "long engineering debugging chat log that occurred in a sidebar sandbox. "
            "Extract the high-level summary, the root cause of the bug, the exact technical fix resolution, "
            "and compile the absolute final, pristine, working version of the code snippet. "
            "You must comply exactly with the required structured JSON output schema."
        )

        # Execute the schema-enforced payload request
        response = self.client.models.generate_content(
            model=self.model_name,
            contents=delta_contents,
            config=types.GenerateContentConfig(
                system_instruction=system_instruction,
                temperature=0.1,  # Low temperature to maximize extraction stability
                response_mime_type="application/json",
                response_schema=SquashSummary,
            )
        )

        # The SDK automatically builds out and populates the parsed Pydantic object
        # within response.parsed
        if response.parsed:
            return response.parsed
            
        raise RuntimeError("Failed to generate a structured squash summary from Gemini.")