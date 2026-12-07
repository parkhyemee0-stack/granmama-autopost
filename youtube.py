"""릴스 영상을 유튜브 '부자 할머니' 채널에 쇼츠로 올립니다.

필요한 GitHub Secrets: YT_CLIENT_ID, YT_CLIENT_SECRET, YT_REFRESH_TOKEN
(없으면 조용히 건너뜁니다. 실패해도 인스타 게시는 그대로 둡니다.)
"""
import json
import os
import urllib.parse
import urllib.request


def _access_token():
    data = urllib.parse.urlencode({
        "client_id": os.environ["YT_CLIENT_ID"].strip(),
        "client_secret": os.environ["YT_CLIENT_SECRET"].strip(),
        "refresh_token": os.environ["YT_REFRESH_TOKEN"].strip(),
        "grant_type": "refresh_token",
    }).encode()
    with urllib.request.urlopen("https://oauth2.googleapis.com/token", data, timeout=30) as r:
        return json.load(r)["access_token"]


def upload_short(video_path, title, description, tags=()):
    if not all(os.environ.get(k) for k in ("YT_CLIENT_ID", "YT_CLIENT_SECRET", "YT_REFRESH_TOKEN")):
        print("유튜브 키가 없어 쇼츠 업로드를 건너뜁니다.")
        return None
    token = _access_token()
    title = title.strip()
    if "#shorts" not in title.lower():
        title = f"{title} #Shorts"
    meta = {
        "snippet": {"title": title[:100], "description": description[:4900],
                    "tags": list(tags), "categoryId": "22", "defaultLanguage": "ko"},
        "status": {"privacyStatus": "public", "selfDeclaredMadeForKids": False},
    }
    data = open(video_path, "rb").read()
    req = urllib.request.Request(
        "https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status",
        data=json.dumps(meta).encode(), method="POST",
        headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json; charset=UTF-8",
                 "X-Upload-Content-Type": "video/mp4", "X-Upload-Content-Length": str(len(data))})
    with urllib.request.urlopen(req, timeout=60) as r:
        url = r.headers["Location"]
    req = urllib.request.Request(url, data=data, method="PUT",
                                 headers={"Authorization": f"Bearer {token}", "Content-Type": "video/mp4"})
    with urllib.request.urlopen(req, timeout=600) as r:
        vid = json.load(r)["id"]
    print(f"유튜브 쇼츠 게시 완료! https://youtube.com/shorts/{vid}")
    return vid
