import os
import subprocess
from google import genai

types = genai.types


def run_python_file(working_directory, file_path, args=[]):
    abs_working_dir = os.path.abspath(working_directory)
    target_file = os.path.abspath(os.path.join(working_directory, file_path))

    if not target_file.startswith(abs_working_dir):
        return f'Error: Cannot execute "{file_path}" as it is outside the permitted working directory'
    if not os.path.exists(target_file):
        return f'Error: File "{file_path}" not found.'
    if not target_file.endswith(".py"):
        return f'Error: "{file_path}" is not a Python file.'

    try:
        result = subprocess.run(
            ['uv', 'run', target_file, *args],
            capture_output=True,
            text=True,
            timeout=30,
            cwd=abs_working_dir,
        )

        output = []

        result.stdout and output.append(f'STDOUT: {result.stdout}')
        result.stderr and output.append(f'STDERR: {result.stderr}')
        result.returncode != 0 and output.append(
            f'Process exited with code {result.returncode}')

        return "\n".join(output) if output else "No output produced."

    except subprocess.TimeoutExpired as e:
        return f'Error: timeout after {e.timeout} seconds'
    except Exception as e:
        return f'Error: cannot execute python file: {e}'


schema_run_python_file = types.FunctionDeclaration(
    name="run_python_file",
    description="Executes a Python file within the working directory and returns the output from the interpreter.",
    parameters=types.Schema(
        type=types.Type.OBJECT,
        properties={
            "file_path": types.Schema(
                type=types.Type.STRING,
                description="The path of the Python file to execute, relative to the working directory.",
            ),
            "args": types.Schema(
                type=types.Type.ARRAY,
                items=types.Schema(
                    type=types.Type.STRING,
                    description="Optional arguments to pass to the Python file.",
                ),
                description="Optional arguments to pass to the Python file.",
            ),
        },
        required=["file_path"],
    ),
)
