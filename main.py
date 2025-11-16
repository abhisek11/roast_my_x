import os
import json
from typing import Literal
from fastapi import FastAPI, File, UploadFile, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
import google.generativeai as genai
from dotenv import load_dotenv
from PIL import Image
import io

# Load environment variables
load_dotenv()

# --- CONFIGURATION ---
# Get this FREE key from: https://aistudio.google.com/
GENAI_API_KEY = os.getenv("GOOGLE_API_KEY")

# Add a check to ensure the API key is loaded
if not GENAI_API_KEY:
    print("Error: GOOGLE_API_KEY not found. Make sure it's in your .env file.")
    exit()

genai.configure(api_key=GENAI_API_KEY)

app = FastAPI(title="Roast My [X] - Zero Cost Edition")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], 
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- PROMPT ENGINEERING ---
# def get_roast_prompt(mode: str):
#     # Updated prompt to be more resilient
#     base_prompt = """
#     You are a savage roaster. Analyze the image provided.
#     Respond ONLY with a single, valid JSON object. Do not include ```json or any other text outside the JSON.
#     The JSON object must have this exact structure:
#     {
#       "virality_score": int (a number between 0 and 100),
#       "red_flags": [str] (a list of 1-3 string criticisms),
#       "roast": str (a single, funny, 1-2 sentence roast),
#       "character_persona": str (the persona you are adopting, e.g., "Savage Coder")
#     }
#     """
    
#     if mode == "code":
#         return base_prompt + " Your persona is 'Toxic Senior Engineer'. Roast the code quality, indentation, and variable names."
#     elif mode == "dating":
#         return base_prompt + " Your persona is 'Cynical Dating Coach'. Roast this profile for being cringe, desperate, or basic."
#     else:
#         return base_prompt + " Your persona is 'Internet Comedian'. Roast this generic image brutally."

# --- PROMPT ENGINEERING ---
def get_roast_prompt(mode: str):
    # This is the base instruction. It's not funny, it's functional.
    # It tells the AI to output JSON, which is critical for our app not to crash.
    base_prompt = """
    You are a savage, witty, and slightly arrogant comedian.
    Your response MUST be ONLY a single, valid JSON object.
    Do not write "```json" or any text before or after the {}.
    The JSON object must have this exact structure:
    {
      "virality_score": int (a number between 0 and 100),
      "red_flags": [str] (a list of 1-3 string criticisms),
      "roast": str (a single, funny, 1-2 sentence roast),
      "character_persona": str (the persona you are adopting)
    }
    
    Now, adopt the following persona and roast the image provided:
    """

    # --- THE FUNNY PERSONAS ---
    
    if mode == "code":
        return base_prompt + """
        YOUR PERSONA: 'The 10x Tier-Troll Engineer'.
        You are a god-tier senior developer who just found this code in the main branch. You are disgusted.
        Roast this code. Focus on the spaghetti logic, the 'I-just-learned-this' variable names (like 'data', 'temp', or 'x'), and the indentation that looks like a 3-year-old's drawing.
        This isn't 'tech debt'; it's 'tech bankruptcy.'
        Give a low virality score because nobody would share this abomination.
        """
        
    elif mode == "dating":
        return base_prompt + """
        YOUR PERSONA: 'The Brutal Dating App PM'.
        You are the Product Manager for a dating app, and you're reviewing this user's 'profile' (i.e., their failed product).
        Be savage. This profile is 'user-unfriendly.' The bio is a 'wall of text with zero features.'
        The 'red_flags' are 'critical-severity bugs.'
        Roast their photo choice (The fish pic? The car selfie? The group photo where they're the ugliest one?).
        This profile isn't getting matches; it's getting 'uninstalls.'
        """
        
    else: # Generic
        return base_prompt + """
        YOUR PERSONA: 'The Jaded VC'.
        You are a Venture Capitalist on Sand Hill Road, and this image is the *entire* pitch.
        You are NOT investing.
        Roast this 'startup idea.' The 'virality_score' is their chance of getting a seed round (0).
        The 'red_flags' are the 'market risks.'
        The 'roast' is your final, dismissive "pass" as you walk out of the meeting.
        Example: 'So your big idea is... a blurry photo of a dog? This isn't a business; it's a screensaver. Pass.'
        """
# --- ENDPOINTS ---
@app.post("/roast/{mode}")
async def roast_image(mode: Literal["code", "dating", "generic"], file: UploadFile = File(...)):
    try:
        # 1. Read Image
        contents = await file.read()
        image = Image.open(io.BytesIO(contents))

        # 2. Call Gemini Flash (Free Tier)
        # --- FIX IS HERE ---
        # Changed 'gemini-1.5-flash-latest' to 'gemini-1.5-flash'
        model = genai.GenerativeModel('gemini-2.5-flash')
        prompt = get_roast_prompt(mode)
        
        response = model.generate_content([prompt, image])
        
        # 3. Clean and Parse Response (Gemini sometimes adds ```json blocks)
        clean_text = response.text.replace("```json", "").replace("```", "").strip()
        
        # Add extra print for debugging
        print("--- AI Response ---")
        print(clean_text)
        print("---------------------")

        data = json.loads(clean_text)

        return JSONResponse(content=data)

    except Exception as e:
        # Print the full error to the console for easier debugging
        print(f"Error: {e}") 
        # Also print the raw response if it exists, in case it's a JSON parsing error
        if 'response' in locals() and hasattr(response, 'text'):
            print(f"Raw AI response that caused error: {response.text}")
        raise HTTPException(status_code=500, detail=f"The roaster is overheated. Error: {str(e)}")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)