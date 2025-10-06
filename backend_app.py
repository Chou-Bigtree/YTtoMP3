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
# 允許來自任何來源的跨域請求，這樣我們的 HTML 前端才能呼叫它
CORS(app)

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
        # 在 Vercel 這類無伺服器環境，每次請求都是獨立的，但清理是個好習慣
        output_dir = "/tmp/outputs" # Vercel 唯一可寫入的目錄是 /tmp
        if not os.path.exists(output_dir):
            os.makedirs(output_dir)
            
        for f in os.listdir(output_dir):
            if f.endswith('.mp3'):
                os.remove(os.path.join(output_dir, f))

        # 設定 yt-dlp 選項，與 Colab 中的設定相同
        # 將輸出檔案指定到 /tmp/outputs 目錄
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
            # 移除檔名中不安全的字元
            safe_title = re.sub(r'[\\/*?:"<>|]', "", title)
            mp3_filename = f"{safe_title}.mp3"
            mp3_filepath = os.path.join(output_dir, mp3_filename)

        # 檢查檔案是否存在
        if os.path.exists(mp3_filepath):
            # 回傳成功的 JSON，包含檔案名稱
            return jsonify({'success': True, 'fileName': mp3_filename})
        else:
            return jsonify({'success': False, 'error': '轉檔失敗，找不到檔案'}), 500

    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

# 建立一個路由來提供下載功能
@app.route('/download/<filename>')
def download_file(filename):
    # send_from_directory 會安全地從指定資料夾傳送檔案
    return send_from_directory("/tmp/outputs", filename, as_attachment=True)

# 讓 Flask 應用開始運行 (在本機測試時使用)
if __name__ == '__main__':
    app.run(debug=True, port=5000)

