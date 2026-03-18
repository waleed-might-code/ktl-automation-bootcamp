import os
import base64
from io import BytesIO
from flask import Flask, render_template, request, jsonify
from groq import Groq
from PIL import Image
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)
app.config['MAX_CONTENT_LENGTH'] = 10 * 1024 * 1024  # 10MB max

client = Groq(api_key=os.environ.get("GROQ_API_KEY"))

def resize_image(image_data):
    """Resize image to max 1024px while maintaining aspect ratio"""
    img = Image.open(BytesIO(image_data))
    
    # Convert RGBA to RGB if necessary
    if img.mode == 'RGBA':
        img = img.convert('RGB')
    
    # Resize if needed
    max_size = 1024
    if max(img.size) > max_size:
        ratio = max_size / max(img.size)
        new_size = tuple(int(dim * ratio) for dim in img.size)
        img = img.resize(new_size, Image.Resampling.LANCZOS)
    
    # Convert to base64
    buffered = BytesIO()
    img.save(buffered, format="JPEG", quality=85)
    return base64.b64encode(buffered.getvalue()).decode('utf-8')

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/analyze', methods=['POST'])
def analyze():
    try:
        if 'image' not in request.files:
            return jsonify({'error': 'No image uploaded'}), 400
        
        file = request.files['image']
        if file.filename == '':
            return jsonify({'error': 'No image selected'}), 400
        
        # Read and resize image
        image_data = file.read()
        b64_image = resize_image(image_data)
        
        # Analyze with Groq vision
        prompt = """You are the Meme Lawyer, a hilarious legal expert who judges memes in a courtroom setting.

Analyze this meme and provide your verdict in the following format:

VERDICT: [Elite / Mid / Too Niche / Stay in Drafts]
HUMOR_SCORE: [0-10]
CLARITY_SCORE: [0-10]
ANALYSIS: [2-3 sentences explaining why it works or flops]
BETTER_CAPTION: [Suggest a better caption if needed, or say "Caption is perfect"]
CLOSING: [A funny courtroom-style closing statement]

Be witty, sharp, and entertaining. Use legal terminology mixed with internet slang."""
        
        response = client.chat.completions.create(
            model="meta-llama/llama-4-scout-17b-16e-instruct",
            messages=[{
                "role": "user",
                "content": [
                    {"type": "text", "text": prompt},
                    {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{b64_image}"}}
                ]
            }],
            max_tokens=800,
            temperature=0.8
        )
        
        result_text = response.choices[0].message.content
        
        # Parse the response
        lines = result_text.strip().split('\n')
        result = {
            'verdict': '',
            'humor_score': '',
            'clarity_score': '',
            'analysis': '',
            'better_caption': '',
            'closing': ''
        }
        
        current_key = None
        for line in lines:
            line = line.strip()
            if line.startswith('VERDICT:'):
                result['verdict'] = line.replace('VERDICT:', '').strip()
            elif line.startswith('HUMOR_SCORE:'):
                result['humor_score'] = line.replace('HUMOR_SCORE:', '').strip()
            elif line.startswith('CLARITY_SCORE:'):
                result['clarity_score'] = line.replace('CLARITY_SCORE:', '').strip()
            elif line.startswith('ANALYSIS:'):
                current_key = 'analysis'
                result['analysis'] = line.replace('ANALYSIS:', '').strip()
            elif line.startswith('BETTER_CAPTION:'):
                current_key = 'better_caption'
                result['better_caption'] = line.replace('BETTER_CAPTION:', '').strip()
            elif line.startswith('CLOSING:'):
                current_key = 'closing'
                result['closing'] = line.replace('CLOSING:', '').strip()
            elif line and current_key:
                result[current_key] += ' ' + line
        
        return jsonify(result)
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5100, debug=False)
