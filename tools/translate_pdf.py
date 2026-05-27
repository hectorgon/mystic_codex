import os
import sys
import time
from google import genai

def main():
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        print("Error: GEMINI_API_KEY environment variable is not set.")
        print("Please set it by running: $env:GEMINI_API_KEY='your_api_key'")
        sys.exit(1)

    # The client automatically picks up the GEMINI_API_KEY from the environment
    client = genai.Client()
    
    # Use relative paths from the repository root
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    pdf_path = os.path.join(base_dir, "corpus", "Xiangpu- notes on fragrance.pdf")
    
    if not os.path.exists(pdf_path):
        print(f"Error: Could not find {pdf_path}")
        sys.exit(1)

    print(f"Uploading '{pdf_path}' to Gemini API using the new SDK...")
    try:
        sample_file = client.files.upload(file=pdf_path)
    except Exception as e:
        print(f"Failed to upload file: {e}")
        sys.exit(1)
    
    print(f"Uploaded file as: {sample_file.uri}")
    print("Waiting for file processing to complete...")
    
    # Wait for the file to finish processing
    while sample_file.state.name == "PROCESSING":
        print(".", end="", flush=True)
        time.sleep(5)
        sample_file = client.files.get(name=sample_file.name)
    
    if sample_file.state.name == "FAILED":
        print("\nError: File processing failed on Gemini's servers.")
        sys.exit(1)
        
    print("\nFile processed successfully! Starting OCR and Translation...")
    
    prompt = """
    You are an expert translator. 
    1. Extract all the text from this document.
    2. Translate the Chinese text into English.
    3. Format the final output as a clean Markdown document.
    4. Preserve the original structure, lists, and headings as closely as possible.
    """
    
    print("Generating translation using gemini-1.5-pro... (This may take a few minutes)")
    try:
        response = client.models.generate_content(
            model="gemini-2.5-pro",
            contents=[sample_file, prompt]
        )
    except Exception as e:
        print(f"Error during generation: {e}")
        sys.exit(1)
    
    output_path = os.path.join(base_dir, "corpus", "Xiangpu- notes on fragrance_translated.md")
    
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(response.text)
        
    print(f"\nSuccess! Translated document saved to:\n{output_path}")
    
    # Clean up the file from Google's servers
    try:
        client.files.delete(name=sample_file.name)
        print("Cleaned up temporary file from Gemini API.")
    except Exception as e:
        print(f"Warning: Could not delete temporary file: {e}")

if __name__ == "__main__":
    main()
