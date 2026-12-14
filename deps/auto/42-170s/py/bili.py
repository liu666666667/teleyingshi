# coding=utf-8
# 哔哩哔哩 自建源：纯标准库，wbi 签名搜索 + 视频详情 + 720P 直链
import json
import time
import random
import string
import hashlib
import ssl
import sys
import urllib.request
import urllib.parse

sys.path.append('..')

try:
    from base.spider import Spider as _Spider
except Exception:
    class _Spider(object):
        pass

UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/151.0.0.0 Safari/537.36'
REF = 'https://www.bilibili.com/'
TAB = [46, 47, 18, 2, 53, 8, 23, 32, 15, 50, 10, 31, 58, 3, 45, 35, 27, 43, 5, 49, 33, 9, 42, 19, 29, 28, 14, 39, 12,
       38, 41, 13, 37, 48, 7, 16, 24, 55, 40, 61, 26, 17, 0, 1, 60, 51, 30, 4, 22, 25, 54, 21, 56, 59, 6, 63, 57, 62,
       11, 36, 20, 34, 44, 52]

_CTX = ssl._create_unverified_context()
_OPENER = urllib.request.build_opener(urllib.request.HTTPSHandler(context=_CTX))


def _get(url, params=None, headers=None, timeout=15):
    if params:
        url += ('&' if '?' in url else '?') + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers=headers or {})
    with _OPENER.open(req, timeout=timeout) as r:
        return r.read().decode('utf-8', 'ignore')


def _clean(s):
    return str(s or '').replace('<em class="keyword">', '').replace('</em>', '').replace('&quot;', '"').replace('&amp;', '&')


class Spider(_Spider):
    def getName(self):
        return '哔哩哔哩'

    def init(self, extend=''):
        if extend:
            self.extend = extend
        self.cookie = self._cookie()
        self.wbi_key = ''
        self.wbi_ts = 0

    def _cookie(self):
        parts = []
        try:
            ext = getattr(self, 'extend', '')
            cfg = json.loads(ext) if isinstance(ext, str) and ext.strip().startswith('{') else (ext if isinstance(ext, dict) else {})
            c = str(cfg.get('cookie') or '')
            if '=' in c:
                parts.append(c.strip().strip(';'))
        except Exception:
            pass
        for t in (self._local_cookie(), self._buvid()):
            if t:
                parts.append(t.strip().strip(';'))
        out = []
        seen = set()
        for p in '; '.join(parts).split(';'):
            p = p.strip()
            if not p or '=' not in p:
                continue
            k = p.split('=', 1)[0].strip()
            if k in seen:
                continue
            seen.add(k)
            out.append(p)
        return '; '.join(out)

    def _local_cookie(self):
        texts = []
        for path in ('/sdcard/TVBox/bili_cookie.txt', '/storage/emulated/0/TVBox/bili_cookie.txt', '/sdcard/TV/.bili', '/storage/emulated/0/TV/.bili', '/sdcard/TVBox/.bili', '/storage/emulated/0/TVBox/.bili', 'TVBox/bili_cookie.txt', 'bili_cookie.txt'):
            try:
                with open(path, 'r', encoding='utf-8') as f:
                    texts.append(f.read())
            except Exception:
                pass
        try:
            texts.append(_get('http://127.0.0.1:9978/file/TVBox/bili_cookie.txt', timeout=3))
        except Exception:
            pass
        for t in texts:
            t = str(t or '').strip()
            if not t:
                continue
            try:
                d = json.loads(t)
                if isinstance(d, dict):
                    t = str(d.get('cookie') or d.get('Cookie') or '')
            except Exception:
                pass
            if 'SESSDATA=' in t or 'bili_jct=' in t:
                return t
        return ''

    def _hdr(self):
        return {'User-Agent': UA, 'Referer': REF, 'Cookie': self.cookie}

    def _buvid(self):
        try:
            d = json.loads(_get('https://api.bilibili.com/x/frontend/finger/spi',
                                headers={'User-Agent': UA}))
            b3 = d['data']['b_3']
            b4 = d['data']['b_4']
            return 'buvid3=%s; buvid4=%s; b_nut=%d' % (b3, b4, int(time.time()))
        except Exception:
            return ''

    def _json(self, url, params=None):
        return json.loads(_get(url, params=params, headers=self._hdr()))

    def _key(self):
        if self.wbi_key and time.time() - self.wbi_ts < 3600:
            return self.wbi_key
        try:
            d = self._json('https://api.bilibili.com/x/web-interface/nav')
            img = d['data']['wbi_img']['img_url'].rsplit('/', 1)[1].split('.')[0]
            sub = d['data']['wbi_img']['sub_url'].rsplit('/', 1)[1].split('.')[0]
            raw = img + sub
            self.wbi_key = ''.join(raw[i] for i in TAB)[:32]
            self.wbi_ts = time.time()
        except Exception:
            self.wbi_key = ''
        return self.wbi_key

    def _sign(self, params):
        p = dict(params)
        p['wts'] = str(int(time.time()))
        q = '&'.join('%s=%s' % (k, urllib.parse.quote(str(v), safe='')) for k, v in sorted(p.items()))
        p['w_rid'] = hashlib.md5((q + self._key()).encode()).hexdigest()
        return urllib.parse.urlencode(p)

    def _search(self, key, pg=1):
        try:
            return self._search_inner(key, pg)
        except Exception:
            return []

    def _search_inner(self, key, pg=1):
        q = self._sign({
            'search_type': 'video', 'keyword': key, 'page': pg, 'page_size': 20,
            'order': 'totalrank', 'duration': 0, 'web_location': 1430654,
            'qv_id': ''.join(random.choice(string.ascii_letters + string.digits) for _ in range(32))
        })
        d = self._json('https://api.bilibili.com/x/web-interface/wbi/search/type?' + q)
        if d.get('code') != 0:
            return []
        res = (d.get('data') or {}).get('result') or []
        out = []
        for x in res:
            if x.get('type') != 'video':
                continue
            bv = x.get('bvid') or ''
            if not bv:
                continue
            pic = x.get('pic') or ''
            if pic.startswith('//'):
                pic = 'https:' + pic
            if pic.startswith('http://'):
                pic = 'https://' + pic[7:]
            out.append({
                'vod_id': bv,
                'vod_name': _clean(x.get('title')),
                'vod_pic': pic,
                'vod_remarks': _clean(x.get('duration')) + ' · ' + _clean(x.get('author')),
                'vod_content': _clean(x.get('description')),
                'vod_year': ''
            })
        return out

    def homeContent(self, filter):
        ext = getattr(self, 'extend', '')
        cfg = {}
        if isinstance(ext, dict):
            cfg = ext
        else:
            try:
                cfg = json.loads(ext) if str(ext).strip().startswith('{') else {}
            except Exception:
                cfg = {}
        classes = []
        j = cfg.get('json')
        if j:
            try:
                d = json.loads(_get(j, headers={'User-Agent': UA}))
                classes = d.get('class') or []
            except Exception:
                classes = []
        if not classes and cfg.get('n'):
            classes = [{'type_name': cfg['n'], 'type_id': cfg['n']}]
        return {'class': classes}

    def homeVideoContent(self):
        try:
            d = self._json('https://api.bilibili.com/x/web-interface/popular', {'ps': 20, 'pn': 1})
            out = []
            for x in (d.get('data') or {}).get('list') or []:
                pic = x.get('pic') or ''
                if pic.startswith('//'):
                    pic = 'https:' + pic
                if pic.startswith('http://'):
                    pic = 'https://' + pic[7:]
                out.append({
                    'vod_id': x.get('bvid'),
                    'vod_name': _clean(x.get('title')),
                    'vod_pic': pic,
                    'vod_remarks': _clean((x.get('owner') or {}).get('name')),
                    'vod_content': _clean(x.get('desc'))
                })
            return {'list': out}
        except Exception:
            return {'list': []}

    def categoryContent(self, tid, pg, filter, extend):
        pg = int(pg or 1)
        items = self._search(tid, pg)
        return {'list': items, 'page': pg, 'pagecount': 9999, 'limit': 20, 'total': 999999}

    def searchContent(self, key, quick, pg='1'):
        pg = int(pg or 1)
        return {'list': self._search(key, pg), 'page': pg, 'pagecount': 9999, 'limit': 20, 'total': 999999}

    def detailContent(self, ids):
        try:
            return self._detail(ids)
        except Exception:
            return {'list': []}

    def _detail(self, ids):
        bvid = str(ids[0]).split('|')[0]
        d = self._json('https://api.bilibili.com/x/web-interface/view', {'bvid': bvid})
        if d.get('code') != 0 or not d.get('data'):
            return {'list': []}
        v = d['data']
        pages = v.get('pages') or [{'cid': v.get('cid'), 'part': v.get('title')}]
        eps = []
        for i, p in enumerate(pages):
            cid = p.get('cid')
            if not cid:
                continue
            nm = _clean(p.get('part') or ('P%d' % (i + 1))).replace('$', ' ').replace('#', ' ')
            eps.append('%s$%s|%s' % (nm, bvid, cid))
        pic = v.get('pic') or ''
        if pic.startswith('//'):
            pic = 'https:' + pic
        if pic.startswith('http://'):
            pic = 'https://' + pic[7:]
        year = ''
        try:
            year = time.strftime('%Y', time.localtime(v.get('pubdate') or 0))
        except Exception:
            pass
        vod = {
            'vod_id': bvid,
            'vod_name': _clean(v.get('title')),
            'vod_pic': pic,
            'vod_year': year,
            'vod_area': '哔哩哔哩',
            'vod_remarks': '%sP' % len(eps),
            'vod_actor': _clean((v.get('owner') or {}).get('name')),
            'vod_content': _clean(v.get('desc')),
            'vod_play_from': 'B站',
            'vod_play_url': '#'.join(eps)
        }
        return {'list': [vod]}

    def playerContent(self, flag, id, vipFlags):
        try:
            return self._player(id)
        except Exception:
            return {'parse': 0, 'playUrl': '', 'url': '',
                    'header': {'User-Agent': UA, 'Referer': REF}}

    def _player(self, id):
        parts = str(id).split('|')
        bvid, cid = parts[0], parts[1] if len(parts) > 1 else ''
        if not cid:
            d = self._json('https://api.bilibili.com/x/web-interface/view', {'bvid': bvid})
            cid = str(((d.get('data') or {}).get('cid')) or '')
        best_q = 0
        best_url = ''
        qns = [120, 112, 80, 64] if 'SESSDATA=' in self.cookie else [64]
        for qn in qns:
            d = self._json('https://api.bilibili.com/x/player/playurl', {
                'bvid': bvid, 'cid': cid, 'qn': qn, 'fnval': (129 if qn >= 120 else 1), 'fourk': 1,
                'platform': 'pc', 'high_quality': 1
            })
            try:
                q = int((d.get('data') or {}).get('quality') or 0)
                u = d['data']['durl'][0]['url']
            except Exception:
                q, u = 0, ''
            if u and q >= best_q:
                best_q, best_url = q, u
            if q >= qn:
                break
        return {'parse': 0, 'playUrl': '', 'url': best_url,
                'header': {'User-Agent': UA, 'Referer': REF}}

    def isVideoFormat(self, url):
        return False

    def manualVideoCheck(self):
        return False

    def destroy(self):
        pass