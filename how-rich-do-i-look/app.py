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

def resize_image(image_data):
    """Resize image to max 1024px while maintaining aspect ratio"""
    img = Image.open(io.BytesIO(image_data))
    
    # Convert RGBA to RGB if needed
    if img.mode == 'RGBA':
        img = img.convert('RGB')
    
    # Resize if needed
    max_size = 1024
    if max(img.size) > max_size:
        ratio = max_size / max(img.size)
        new_size = tuple(int(dim * ratio) for dim in img.size)
        img = img.resize(new_size, Image.Resampling.LANCZOS)
    
    # Convert to JPEG bytes
    buffer = io.BytesIO()
    img.save(buffer, format='JPEG', quality=85)
    return buffer.getvalue()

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
        resized_image = resize_image(image_data)
        b64_image = base64.b64encode(resized_image).decode('utf-8')
        
        # Call Groq vision API
        prompt = """Analyze this image and provide an exaggerated, humorous fake wealth analysis based purely on visual cues. Be savage but funny.

Return your analysis in this EXACT format:

WEALTH_TIER: [One of: Broke Royalty / Middle Class Millionaire / Fake Flexer / Trust Fund Vibes / Actual Rich / Generational Wealth]

NET_WORTH: [Fake estimated range like "$2.47 - $3.50" or "$500K - $2M" or "$50M+"]

LOOKS_RICH: [2-3 specific things in the image that look expensive or wealthy]

LOOKS_FAKE_RICH: [2-3 specific things that look like they're trying too hard or are obviously budget]

ROAST: [One savage but hilarious closing line about their wealth display]"""
        
        response = client.chat.completions.create(
            model="meta-llama/llama-4-scout-17b-16e-instruct",
            messages=[{
                "role": "user",
                "content": [
                    {"type": "text", "text": prompt},
                    {
                        "type": "image_url",
                        "image_url": {
                            "url": f"data:image/jpeg;base64,{b64_image}"
                        }
                    }
                ]
            }],
            temperature=0.8,
            max_tokens=800
        )
        
        result_text = response.choices[0].message.content
        
        # Parse the response
        lines = result_text.strip().split('\n')
        result = {
            'wealth_tier': '',
            'net_worth': '',
            'looks_rich': '',
            'looks_fake_rich': '',
            'roast': ''
        }
        
        current_field = None
        for line in lines:
            line = line.strip()
            if line.startswith('WEALTH_TIER:'):
                result['wealth_tier'] = line.replace('WEALTH_TIER:', '').strip()
            elif line.startswith('NET_WORTH:'):
                result['net_worth'] = line.replace('NET_WORTH:', '').strip()
            elif line.startswith('LOOKS_RICH:'):
                current_field = 'looks_rich'
                content = line.replace('LOOKS_RICH:', '').strip()
                if content:
                    result['looks_rich'] = content
            elif line.startswith('LOOKS_FAKE_RICH:'):
                current_field = 'looks_fake_rich'
                content = line.replace('LOOKS_FAKE_RICH:', '').strip()
                if content:
                    result['looks_fake_rich'] = content
            elif line.startswith('ROAST:'):
                current_field = 'roast'
                content = line.replace('ROAST:', '').strip()
                if content:
                    result['roast'] = content
            elif line and current_field:
                result[current_field] += ' ' + line
        
        return jsonify(result)
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5150, debug=True)
