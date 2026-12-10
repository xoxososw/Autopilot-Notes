"""Build the documentation site from the repository's source notes."""
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
from urllib.parse import quote, unquote

import yaml
from markdown.extensions.toc import slugify_unicode



root = Path(__file__).resolve().parents[1]
source = root / 'docs-site'
generated = source / '.generated'
docs = generated / 'docs'
docs.mkdir(parents=True, exist_ok=True)

tracked = subprocess.check_output(['git', 'ls-files', '-z'], cwd=root)
files = [Path(name.decode()) for name in tracked.split(b'\0') if name]
sections = re.compile(r'^ch(\d+)_(.+)$')
entries = [
    path for path in files
    if (sections.match(path.parts[0]) or path.parts[0] == 'imgs'
        or path.name in {'README.md', 'LICENSE', '文章撰写规范.md'})
    and (root / path).is_file()
]

for existing in docs.rglob('*'):
    if existing.is_file() and existing.relative_to(docs) not in entries:
        existing.unlink()
for path in entries:
    target = docs / path
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(root / path, target)

# Turn directory links in the source notes into links to readable pages.
overviews = {}
for directory in sorted((p for p in docs.rglob('*') if p.is_dir()),
                        key=lambda p: len(p.parts), reverse=True):
    children = sorted(directory.iterdir(), key=lambda p: p.name)
    existing = next((p for p in children if p.is_file()
                     and p.name.lower() in {'readme.md', 'index.md'}), None)
    if existing:
        overviews[directory] = existing
        continue
    destinations = [(p.name, overviews.get(p, p)) for p in children
                    if p in overviews or p.suffix.lower() == '.md']
    if destinations:
        overview = directory / 'index.md'
        links = ''.join(f'- [{label}]({quote(os.path.relpath(target, directory))})\n'
                        for label, target in destinations)
        overview.write_text(f'# {directory.name}\n\n{links}', encoding='utf-8')
        overviews[directory] = overview

for page in docs.rglob('*.md'):
    text = page.read_text(encoding='utf-8-sig', errors='replace')
    if page == docs / 'README.md':
        text = re.sub(r'(?m)^</?(?:div|p)(?: align="center")?>[ ]*$', '', text)
        text = text.replace('](#-', '](#')

    if page.name == '7.1.1 ADAS厂商方案对比.md':
        text = text.replace('](./7.1.2%20智驾芯片.md)', '](./7.1.2%20智驾芯片专题.md)')

    def resolve_directory(match):
        requested = unquote(match[1])
        target = (page.parent / requested).resolve()
        if target not in overviews and requested.startswith('./ch'):
            target = (docs / requested).resolve()
        overview = overviews.get(target)
        if overview is None:
            return match[0]
        return '](' + quote(os.path.relpath(overview, page.parent)) + ')'

    blocks = re.split(r'(?ms)(^`{3,}[^\n]*\n.*?^`{3,}[ ]*$)', text)
    for index in range(0, len(blocks), 2):
        blocks[index] = re.sub(r'\]\(((?![a-zA-Z][a-zA-Z0-9+.-]*:|/)[^()\n]+/)\)', resolve_directory, blocks[index])
    page.write_text(''.join(blocks), encoding='utf-8')

shutil.copyfile(source / 'reader.css', docs / 'reader.css')
shutil.copyfile(source / 'math.js', docs / 'math.js')

def natural(value):
    return [int(part) if part.isdigit() else part.casefold()
            for part in re.split(r'(\d+)', value)]

def nav_for(directory):
    items = []
    for child in sorted(directory.iterdir(), key=lambda p: natural(p.name)):
        if child.is_dir():
            nested = nav_for(child)
            if nested:
                items.append({child.name: nested})
        elif child.suffix.lower() == '.md':
            label = '概览' if child.stem.lower() in {'readme', 'index'} else child.stem
            items.append({label: child.relative_to(docs).as_posix()})
    return items

nav = [{'首页': 'README.md'}]
for directory in sorted(docs.iterdir()):
    chapter = sections.match(directory.name)
    if chapter:
        items = nav_for(directory)
        if items:
            nav.append({f'{int(chapter[1]):02d} {chapter[2]}': items})
nav.append({'文章撰写规范': '文章撰写规范.md'})

config = {
    'site_name': '自动驾驶笔记',
    'repo_url': 'https://github.com/gotonote/Autopilot-Notes',
    'repo_name': 'gotonote/Autopilot-Notes',
    'copyright': '内容来自 gotonote/Autopilot-Notes · Apache License 2.0',
    'docs_dir': 'docs',
    'site_dir': '../site',
    'use_directory_urls': False,
    'theme': {
        'name': 'material', 'language': 'zh', 'font': False,
        'palette': {'primary': 'teal', 'accent': 'teal'},
        'features': ['navigation.path',
                     'navigation.footer', 'search.highlight', 'content.code.copy'],
    },
    'plugins': [{'search': {'lang': 'zh'}}],
    'markdown_extensions': ['tables', 'attr_list', 'md_in_html', 'fenced_code',
        {'toc': {'permalink': True, 'slugify': slugify_unicode}},
        'pymdownx.highlight', 'pymdownx.superfences',
        {'pymdownx.arithmatex': {'generic': True}}],
    'extra_css': ['reader.css'],
    'extra_javascript': ['math.js', 'https://cdn.jsdelivr.net/npm/mathjax@3/es5/tex-mml-chtml.js'],
    'nav': nav,
}
config_path = generated / 'mkdocs.yml'
config_text = yaml.dump(config, allow_unicode=True, sort_keys=False)
config_path.write_text(config_text, encoding='utf-8')
subprocess.run([sys.executable, '-m', 'mkdocs', 'build', '-f', str(config_path)], check=True)
