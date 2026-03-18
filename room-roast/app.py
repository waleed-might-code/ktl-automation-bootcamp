import os
import base64
import io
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
    img = Image.open(io.BytesIO(image_data))
    
    # Convert RGBA to RGB if necessary
    if img.mode == 'RGBA':
        img = img.convert('RGB')
    
    # Resize if larger than 1024px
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
            return jsonify({'error': 'No image provided'}), 400
        
        file = request.files['image']
        if file.filename == '':
            return jsonify({'error': 'No image selected'}), 400
        
        # Read and resize image
        image_data = file.read()
        resized_image = resize_image(image_data)
        b64_image = base64.b64encode(resized_image).decode('utf-8')
        
        # Call Groq vision API
        prompt = """Analyze this room photo and provide a savage roast with the following information:

1. ROOM_TYPE: What type of room is this? (bedroom, living room, office, etc.)
2. CLEANLINESS_SCORE: Rate cleanliness from 0-100
3. AESTHETIC_SCORE: Rate aesthetic/style from 0-100
4. ROAST: Write a 3-4 sentence roast about this room. Be savage but funny. Comment on the mess, decor choices, organization, and what it says about the person.
5. COMPLIMENT: Find ONE genuine compliment about the room
6. SAVAGE_LINER: End with one brutal, memorable one-liner roast

Format your response EXACTLY like this:
ROOM_TYPE: [type]
CLEANLINESS_SCORE: [number]
AESTHETIC_SCORE: [number]
ROAST: [paragraph]
COMPLIMENT: [sentence]
SAVAGE_LINER: [one-liner]"""
        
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
        result = {}
        
        for line in lines:
            if ':' in line:
                key, value = line.split(':', 1)
                key = key.strip().lower().replace('_', '')
                value = value.strip()
                
                if 'roomtype' in key or 'room type' in key:
                    result['room_type'] = value
                elif 'cleanliness' in key:
                    result['cleanliness_score'] = value
                elif 'aesthetic' in key:
                    result['aesthetic_score'] = value
                elif 'compliment' in key:
                    result['compliment'] = value
                elif 'savage' in key or 'liner' in key:
                    result['savage_liner'] = value
                elif 'roast' in key:
                    # Roast might be multi-line, collect it
                    roast_start = lines.index(line)
                    roast_lines = [value]
                    for i in range(roast_start + 1, len(lines)):
                        if ':' not in lines[i] or lines[i].startswith(' '):
                            roast_lines.append(lines[i].strip())
                        else:
                            break
                    result['roast'] = ' '.join(roast_lines)
        
        return jsonify(result)
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5005, debug=False)
