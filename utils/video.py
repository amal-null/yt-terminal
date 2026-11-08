from yt_dlp import YoutubeDL

from yt_dlp import YoutubeDL

# Test URL
URL = "https://www.youtube.com/watch?v=6uB65PdasQI"

# Class for handling meta tags, video downloading and audio downloading
class VideoDownload():
    def __init__(self, url):
        self.url = url
        with YoutubeDL({"quiet": True}) as ydl:
            self.info = ydl.extract_info(self.url, download=False)

    def get_info(self):
        return [self.info["title"], self.info["uploader"], self.info["duration"], self.info["view_count"]]
        
    def get_resolutions(self):
        return sorted({f.get("height") for f in self.info["formats"] if f.get("ext") in ("mp4", "webm") and f.get("height")})
