"""Download a pinned source snapshot, excluding rendered videos and previews."""
import concurrent.futures
import json
from pathlib import Path
import urllib.request

ROOT = Path(__file__).resolve().parent
REPO = 'shinakami/magic-circle-art'

def get(url):
    request = urllib.request.Request(url, headers={'User-Agent': 'MagicCircleConsole'})
    with urllib.request.urlopen(request, timeout=90) as response:
        return response.read()

def main():
    tree = json.loads(get(f'https://api.github.com/repos/{REPO}/git/trees/main?recursive=1'))
    sha = tree['sha']
    if tree.get('truncated'):
        raise RuntimeError('GitHub returned an incomplete source tree; retry later.')
    # The console lives in this same repository. Only download the artwork
    # sources so future syncs never copy the console back inside its own cache.
    files = [x['path'] for x in tree['tree'] if x['type'] == 'blob'
             and x['path'].startswith('projects/')
             and (Path(x['path']).suffix in {'.py', '.glsl', '.svg', '.txt', '.md'}
                  or '/assets/' in x['path'])]
    def download(name):
        destination = ROOT / 'upstream' / name
        data = get(f'https://raw.githubusercontent.com/{REPO}/{sha}/{name}')
        destination.parent.mkdir(parents=True, exist_ok=True)
        temporary = destination.with_suffix(destination.suffix + '.download')
        temporary.write_bytes(data)
        temporary.replace(destination)
        print(name, flush=True)
    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
        list(pool.map(download, files))
    (ROOT / 'upstream' / 'SOURCE.json').write_text(json.dumps({'repository': REPO, 'sha': sha}, indent=2))
    print('Source snapshot ready:', sha)

if __name__ == '__main__':
    main()
