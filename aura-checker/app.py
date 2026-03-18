import os
import base64
import io
from flask import Flask, render_template, request, jsonify
from groq import Groq
from dotenv import load_dotenv
from PIL import Image

load_dotenv()

app = Flask(__name__)
app.config['MAX_CONTENT_LENGTH'] = 10 * 1024 * 1024  # 10MB max

client = Groq(api_key=os.environ.get("GROQ_API_KEY"))

def resize_and_encode_image(image_file):
    """Resize image to max 1024px and return base64 encoded string"""
    try:
        img = Image.open(image_file)
        
        # Convert RGBA to RGB if needed
        if img.mode in ('RGBA', 'LA', 'P'):
            background = Image.new('RGB', img.size, (255, 255, 255))
            if img.mode == 'P':
                img = img.convert('RGBA')
            background.paste(img, mask=img.split()[-1] if img.mode in ('RGBA', 'LA') else None)
            img = background
        
        # Resize if needed
        max_size = 1024
        if max(img.size) > max_size:
            ratio = max_size / max(img.size)
            new_size = tuple(int(dim * ratio) for dim in img.size)
            img = img.resize(new_size, Image.Resampling.LANCZOS)
        
        # Convert to base64
        buffer = io.BytesIO()
        img.save(buffer, format='JPEG', quality=85)
        img_bytes = buffer.getvalue()
        img_base64 = base64.b64encode(img_bytes).decode('utf-8')
        
        return img_base64
    except Exception as e:
        raise Exception(f"Error processing image: {str(e)}")

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/analyze', methods=['POST'])
def analyze():
    try:
        # Get selfie image
        if 'selfie' not in request.files:
            return jsonify({'error': 'Selfie image is required'}), 400
        
        selfie_file = request.files['selfie']
        if selfie_file.filename == '':
            return jsonify({'error': 'No selfie selected'}), 400
        
        # Process selfie
        selfie_base64 = resize_and_encode_image(selfie_file)
        
        # Get music input (either screenshot or text link)
        music_base64 = None
        music_text = request.form.get('music_text', '').strip()
        
        if 'music' in request.files and request.files['music'].filename != '':
            music_file = request.files['music']
            music_base64 = resize_and_encode_image(music_file)
        
        # Build Groq prompt
        prompt = """Analyze this person's aura by combining their selfie with their music taste.

Output EXACTLY in this format:
AURA_SCORE: [number 0-100]
AURA_ARCHETYPE: [one powerful archetype name]
FACE_MUSIC_MATCH: [percentage 0-100]%
VIBE_WORDS: [3-5 strong vibe words separated by commas]
VERDICT: [one cinematic, memorable line about their aura]

Be creative, insightful, and slightly dramatic."""
        
        # Build message content
        content = [{"type": "text", "text": prompt}]
        content.append({"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{selfie_base64}"}})
        
        if music_base64:
            content.append({"type": "text", "text": "Their music taste (Spotify screenshot):"})
            content.append({"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{music_base64}"}})
        elif music_text:
            content.append({"type": "text", "text": f"Their music taste: {music_text}"})
        
        # Call Groq API
        response = client.chat.completions.create(
            model="meta-llama/llama-4-scout-17b-16e-instruct",
            messages=[{"role": "user", "content": content}],
            temperature=0.8,
            max_tokens=500
        )
        
        result_text = response.choices[0].message.content
        
        # Parse response
        lines = result_text.strip().split('\n')
        result = {}
        
        for line in lines:
            if ':' in line:
                key, value = line.split(':', 1)
                key = key.strip().lower().replace('_', '')
                value = value.strip()
                
                if 'aurascore' in key or 'score' in key:
                    result['aura_score'] = value
                elif 'archetype' in key:
                    result['aura_archetype'] = value
                elif 'match' in key or 'facemusicmatch' in key:
                    result['face_music_match'] = value
                elif 'vibe' in key or 'words' in key:
                    result['vibe_words'] = value
                elif 'verdict' in key:
                    result['verdict'] = value
        
        return jsonify(result)
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5003, debug=False)
