"""Retry Wikipedia existence checks that hit HTTP errors (rate limit) with backoff."""
import json, urllib.request, urllib.parse, ssl, time
ctx = ssl.create_default_context(); ctx.check_hostname=False; ctx.verify_mode=ssl.CERT_NONE
def wiki_exists(title, attempt=0):
    url = ('https://en.wikipedia.org/w/api.php?action=query&format=json&titles='
           + urllib.parse.quote(title) + '&redirects=1')
    try:
        req = urllib.request.Request(url, headers={'User-Agent':'Mozilla/5.0 (car-evolution audit; contact local)'})
        with urllib.request.urlopen(req, timeout=20, context=ctx) as r:
            d = json.loads(r.read())
            for pid, p in d.get('query', {}).get('pages', {}).items():
                if pid == '-1' or 'missing' in p:
                    return 'MISSING'
                return p.get('title', title)
    except Exception as e:
        if attempt < 3:
            time.sleep(2 + attempt * 2)
            return wiki_exists(title, attempt + 1)
        return f'ERR {type(e).__name__}'
for t in ['Alpine A290','Tesla Model 3','Tesla Roadster','Tesla Model S Plaid','Rivian R2',
          'Porsche Boxster','Porsche 911','McLaren 720S','Bugatti Chiron','Mercedes-AMG GLC',
          'Toyota GR Sport','Lincoln Town Car','Peugeot E-208','Jaguar E-Type']:
    print(f'  Wikipedia "{t}": {wiki_exists(t)}')
    time.sleep(1.2)
