from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
import yt_dlp
import os
import re

app = Flask(__name__)

# --- 【最終同步版】 ---
# 為了和 vercel.json 完美配合，我們也在此處保留一個明確的 CORS 設定
# 這可以確保萬無一失
CORS(app, origins=["https://chou-bigtree.github.io"])

@app.route('/api/convert', methods=['POST'])
def convert_video():
    data = request.get_json()
    youtube_url = data.get('url')

    if not youtube_url:
        return jsonify({'success': False, 'error': '未提供 YouTube 網址'}), 400

    try:
        output_dir = "/tmp/outputs" 
        if not os.path.exists(output_dir):
            os.makedirs(output_dir)
            
        for f in os.listdir(output_dir):
            if f.endswith('.mp3'):
                os.remove(os.path.join(output_dir, f))

        ydl_opts = {
            'format': 'bestaudio/best',
            'outtmpl': os.path.join(output_dir, '%(title)s.%(ext)s'),
            'postprocessors': [{
                'key': 'FFmpegExtractAudio',
                'preferredcodec': 'mp3',
                'preferredquality': '192',
            }],
            'quiet': True,
        }

        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(youtube_url, download=True)
            title = info.get('title', 'audio')
            safe_title = re.sub(r'[\\/*?:"<>|]', "", title)
            mp3_filename = f"{safe_title}.mp3"
            mp3_filepath = os.path.join(output_dir, mp3_filename)
        
        if os.path.exists(mp3_filepath):
            return jsonify({'success': True, 'fileName': mp3_filename})
        else:
            found_files = [f for f in os.listdir(output_dir) if f.endswith('.mp3')]
            if len(found_files) == 1:
                 return jsonify({'success': True, 'fileName': found_files[0]})
            return jsonify({'success': False, 'error': '轉檔失敗，找不到檔案'}), 500

    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/download/<filename>')
def download_file(filename):
    return send_from_directory("/tmp/outputs", filename, as_attachment=True)

if __name__ == '__main__':
    app.run(debug=True, port=5000)

