"""Threads(쓰레드) 게시. 인스타 게시가 끝난 뒤 같은 카드를 쓰레드에도 올립니다.

환경변수: THREADS_ACCESS_TOKEN (없으면 건너뜀), THREADS_TAG(선택, 기본 할머니의한마디)
쓰레드는 해시태그(주제 태그)를 게시글당 1개만 씁니다.
"""
import json
import os
import time
import urllib.parse
import urllib.request

API = "https://graph.threads.net/v1.0"


def _call(method, path, params):
    data = urllib.parse.urlencode(params).encode()
    if method == "GET":
        req = urllib.request.Request(f"{API}/{path}?{data.decode()}")
    else:
        req = urllib.request.Request(f"{API}/{path}", data=data, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"Threads API 오류 {e.code}: {e.read().decode()}")


def _wait(cid, token):
    for _ in range(30):
        st = _call("GET", cid, {"fields": "status,error_message", "access_token": token})
        if st.get("status") == "FINISHED":
            return
        if st.get("status") in ("ERROR", "EXPIRED"):
            raise RuntimeError(f"Threads 처리 실패: {st}")
        time.sleep(5)
    raise RuntimeError("Threads 처리 시간 초과")


def check():
    token = os.environ.get("THREADS_ACCESS_TOKEN", "").strip()
    if not token:
        print("쓰레드 토큰 없음")
        return
    me = _call("GET", "me", {"fields": "username", "access_token": token})
    print(f"쓰레드 연결 확인 완료: @{me.get('username')}")


def post(image_urls, text, tag=None):
    token = os.environ.get("THREADS_ACCESS_TOKEN", "").strip()
    if not token:
        print("쓰레드 토큰이 없어 쓰레드 게시는 건너뜁니다.")
        return None
    tag = tag or os.environ.get("THREADS_TAG", "할머니의한마디").strip()
    base = {"access_token": token}
    if len(image_urls) == 1:
        cid = _call("POST", "me/threads", {**base, "media_type": "IMAGE", "image_url": image_urls[0],
                                           "text": text, "topic_tag": tag})["id"]
    else:
        kids = []
        for u in image_urls:
            k = _call("POST", "me/threads", {**base, "media_type": "IMAGE", "image_url": u,
                                             "is_carousel_item": "true"})["id"]
            _wait(k, token)
            kids.append(k)
        cid = _call("POST", "me/threads", {**base, "media_type": "CAROUSEL", "children": ",".join(kids),
                                           "text": text, "topic_tag": tag})["id"]
    _wait(cid, token)
    res = _call("POST", "me/threads_publish", {**base, "creation_id": cid})
    print(f"쓰레드 게시 완료! id = {res['id']}")
    return res["id"]
