# --- Backend Flask App ---
# 這是一個使用 Flask 框架建立的簡單後端伺服器。
# 它的功能是接收前端傳來的 YouTube URL，並使用 yt-dlp 處理它。
# 注意：這個檔案需要在支援 Python 的伺服器環境中執行，而不是在瀏覽器中。

from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
import yt_dlp
import os
import re

# 初始化 Flask 應用
app = Flask(__name__)

# --- 【重要更新】 ---
# 為了修正 CORS 錯誤，我們需要更明確地指定允許哪些網站來存取我們的 API。
# 這裡我們明確地告訴伺服器，只允許來自你的 GitHub Pages 網站的請求。
CORS(app, resources={
    r"/api/*": {"origins": "https://chou-bigtree.github.io"},
    r"/download/*": {"origins": "https://chou-bigtree.github.io"}
})

# 定義一個 API 路由 (endpoint) /api/convert
@app.route('/api/convert', methods=['POST'])
def convert_video():
    # 從前端請求中獲取 JSON 資料
    data = request.get_json()
    youtube_url = data.get('url')

    if not youtube_url:
        return jsonify({'success': False, 'error': '未提供 YouTube 網址'}), 400

    try:
        # 清理舊檔案，避免佔用空間
        output_dir = "/tmp/outputs" 
        if not os.path.exists(output_dir):
            os.makedirs(output_dir)
            
        for f in os.listdir(output_dir):
            if f.endswith('.mp3'):
                os.remove(os.path.join(output_dir, f))

        # 設定 yt-dlp 選項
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

        # 開始下載與轉檔
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(youtube_url, download=True)
            title = info.get('title', 'audio')
            safe_title = re.sub(r'[\\/*?:"<>|]', "", title)
            mp3_filename = f"{safe_title}.mp3"
            mp3_filepath = os.path.join(output_dir, mp3_filename)

        # 檢查檔案是否存在
        if os.path.exists(mp3_filepath):
            return jsonify({'success': True, 'fileName': mp3_filename})
        else:
            # 有時候 yt-dlp 輸出的檔名會跟預期的不一樣，我們嘗試尋找唯一的 mp3 檔
            found_files = [f for f in os.listdir(output_dir) if f.endswith('.mp3')]
            if len(found_files) == 1:
                 return jsonify({'success': True, 'fileName': found_files[0]})
            return jsonify({'success': False, 'error': '轉檔失敗，找不到檔案'}), 500

    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

# 建立一個路由來提供下載功能
@app.route('/download/<filename>')
def download_file(filename):
    return send_from_directory("/tmp/outputs", filename, as_attachment=True)

# 讓 Flask 應用開始運行 (在本機測試時使用)
if __name__ == '__main__':
    app.run(debug=True, port=5000)

