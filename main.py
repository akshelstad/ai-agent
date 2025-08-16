import os
import sys
from typing import List

from dotenv import load_dotenv
from google import genai
types = genai.types

from prompts import system_prompt
from call_function import available_functions, call_function

from config import GEMINI_MODEL, MAX_ITERATIONS


def main() -> None:
    load_dotenv()

    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        print("GEMINI_API_KEY must be set in environment", file=sys.stderr)
        sys.exit(1)

    verbose = "--verbose" in sys.argv
    
    initial_args: List[str] = [a for a in sys.argv[1:] if not a.startswith("--")]
    if not initial_args:
        print("AI Agent")
        print(f"\nUsage: uv run main.py {sys.argv[0]} \"initial prompt\" [--verbose]")
        sys.exit(1)

    client = genai.Client(api_key=api_key)

    # Conversation history (Gemini format)
    messages: list[types.Content] = []

    initial_prompt = " ".join(initial_args)
    if verbose:
        print(f"User prompt: {initial_prompt}")

    messages.append(types.Content(role="user", parts=[types.Part(text=initial_prompt)]))

    iters=0
    while True:
        iters += 1
        if iters > MAX_ITERATIONS:
            print(f"Maximum iterations ({MAX_ITERATIONS}) reached.")
            sys.exit(1)

        try:
            response = generate_content(client, messages, verbose)
            if response:
                print("Response:")
                print(response)
                break
        except Exception as e:
            print(f"error in generate_content: {e}")


def generate_content(
    client: genai.Client, 
    messages: list[types.Content], 
    verbose: bool,
) -> None:

    for _ in range(MAX_ITERATIONS):
        resp = client.models.generate_content(
            model=GEMINI_MODEL,
            contents=messages,
            config=types.GenerateContentConfig(
                tools=[available_functions], 
                system_instruction=system_prompt,
            ),
        )

        if verbose:
            print("Prompt tokens:", resp.usage_metadata.prompt_token_count)
            print("Response tokens:", resp.usage_metadata.candidates_token_count)

        if resp.candidates:
            for candidate in resp.candidates:
                function_call_content = candidate.content
                messages.append(function_call_content)
        
        if not resp.function_calls:
            return resp.text

        function_responses = []
        for func_call_part in resp.function_calls:
            func_call_result = call_function(func_call_part, verbose)
            if (
                not func_call_result.parts
                or not func_call_result.parts[0].function_response
            ):
                raise Exception("empty function call result")
            if verbose:
                print(f"-> {func_call_result.parts[0].function_response.response}")
            function_responses.append(func_call_result.parts[0])

        if not function_responses:
            raise Exception("no function responses generated, exiting.")

        messages.append(types.Content(role="user", parts=function_responses))


if __name__ == "__main__":
    main()
