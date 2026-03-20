#!/usr/bin/env python3
"""
WordPress XML Export to Markdown Converter

Converts WordPress WXR export files to individual Markdown files.
Each file contains a post and its associated comments.
"""

import xml.etree.ElementTree as ET
import os
import re
import html
from datetime import datetime
from pathlib import Path
from urllib.parse import urlparse


# XML namespaces
NAMESPACES = {
    'content': 'http://purl.org/rss/1.0/modules/content/',
    'wp': 'http://wordpress.org/export/1.2/',
    'dc': 'http://purl.org/dc/elements/1.1/',
    'excerpt': 'http://wordpress.org/export/1.2/excerpt/',
}

# Register namespaces for proper parsing
for prefix, uri in NAMESPACES.items():
    ET.register_namespace(prefix, uri)


def clean_filename(text):
    """Convert text to a safe filename."""
    if not text:
        text = "untitled"
    
    # Decode HTML entities
    text = html.unescape(text)
    
    # Remove or replace invalid characters
    text = re.sub(r'[<>:"/\\|?*]', '', text)
    text = re.sub(r'[\s]+', '-', text)
    text = re.sub(r'[^\w\-_.]', '', text)
    
    # Limit length
    text = text[:100].strip('-')
    
    return text or "untitled"


def parse_date(date_str):
    """Parse WordPress date format."""
    if not date_str or date_str == '0000-00-00 00:00:00':
        return None
    try:
        return datetime.strptime(date_str, '%Y-%m-%d %H:%M:%S')
    except ValueError:
        return None


def format_date(date_obj):
    """Format date for markdown frontmatter."""
    if date_obj:
        return date_obj.strftime('%Y-%m-%d %H:%M:%S')
    return ''


def extract_cdata(element, default=''):
    """Extract text content from element, handling CDATA."""
    if element is None:
        return default
    text = element.text or default
    # Handle CDATA wrapping
    if text.startswith('<![CDATA[') and text.endswith(']]>'):
        text = text[9:-3]
    return html.unescape(text)


def html_to_markdown(html_content):
    """Basic HTML to Markdown conversion."""
    if not html_content:
        return ''
    
    # Decode HTML entities
    text = html.unescape(html_content)
    
    # Convert common HTML tags to Markdown
    # Blockquotes
    text = re.sub(r'<blockquote[^>]*>(.*?)</blockquote>', lambda m: '> ' + m.group(1).replace('\n', '\n> ') + '\n', text, flags=re.DOTALL | re.IGNORECASE)
    
    # Headers
    for i in range(6, 0, -1):
        text = re.sub(rf'<h{i}[^>]*>(.*?)</h{i}>', rf'{"#" * i} \1\n\n', text, flags=re.DOTALL | re.IGNORECASE)
    
    # Bold and italic
    text = re.sub(r'<strong[^>]*>(.*?)</strong>', r'**\1**', text, flags=re.DOTALL | re.IGNORECASE)
    text = re.sub(r'<b[^>]*>(.*?)</b>', r'**\1**', text, flags=re.DOTALL | re.IGNORECASE)
    text = re.sub(r'<em[^>]*>(.*?)</em>', r'*\1*', text, flags=re.DOTALL | re.IGNORECASE)
    text = re.sub(r'<i[^>]*>(.*?)</i>', r'*\1*', text, flags=re.DOTALL | re.IGNORECASE)
    
    # Links
    text = re.sub(r'<a[^>]+href=["\']([^"\']+)["\'][^>]*>(.*?)</a>', r'[\2](\1)', text, flags=re.DOTALL | re.IGNORECASE)
    
    # Images
    text = re.sub(r'<img[^>]+src=["\']([^"\']+)["\'][^>]*>', r'![](\1)', text, flags=re.IGNORECASE)
    
    # Lists
    text = re.sub(r'<ul[^>]*>(.*?)</ul>', lambda m: re.sub(r'<li[^>]*>(.*?)</li>', r'- \1\n', m.group(1), flags=re.DOTALL | re.IGNORECASE) + '\n', text, flags=re.DOTALL | re.IGNORECASE)
    text = re.sub(r'<ol[^>]*>(.*?)</ol>', lambda m: process_ol(m.group(1)), text, flags=re.DOTALL | re.IGNORECASE)
    
    # Code
    text = re.sub(r'<code[^>]*>(.*?)</code>', r'`\1`', text, flags=re.DOTALL | re.IGNORECASE)
    text = re.sub(r'<pre[^>]*>(.*?)</pre>', r'```\n\1\n```', text, flags=re.DOTALL | re.IGNORECASE)
    
    # Line breaks
    text = re.sub(r'<br\s*/?>', '\n', text, flags=re.IGNORECASE)
    text = re.sub(r'<p[^>]*>(.*?)</p>', r'\1\n\n', text, flags=re.DOTALL | re.IGNORECASE)
    
    # Remove remaining HTML tags
    text = re.sub(r'<[^>]+>', '', text)
    
    # Clean up excessive whitespace
    text = re.sub(r'\n{3,}', '\n\n', text)
    
    return text.strip()


def process_ol(ol_content):
    """Process ordered list items."""
    result = []
    counter = 1
    for match in re.finditer(r'<li[^>]*>(.*?)</li>', ol_content, re.DOTALL | re.IGNORECASE):
        result.append(f'{counter}. {match.group(1)}')
        counter += 1
    return '\n'.join(result) + '\n\n'


def extract_comments(item):
    """Extract all comments from an item."""
    comments = []
    for comment in item.findall('.//wp:comment', NAMESPACES):
        comment_data = {
            'id': extract_cdata(comment.find('wp:comment_id', NAMESPACES)),
            'author': extract_cdata(comment.find('wp:comment_author', NAMESPACES)),
            'email': extract_cdata(comment.find('wp:comment_author_email', NAMESPACES)),
            'url': extract_cdata(comment.find('wp:comment_author_url', NAMESPACES)),
            'date': extract_cdata(comment.find('wp:comment_date', NAMESPACES)),
            'content': extract_cdata(comment.find('wp:comment_content', NAMESPACES)),
            'approved': extract_cdata(comment.find('wp:comment_approved', NAMESPACES)),
            'parent': extract_cdata(comment.find('wp:comment_parent', NAMESPACES)),
        }
        if comment_data['approved'] == '1':  # Only include approved comments
            comments.append(comment_data)
    return comments


def extract_categories(item):
    """Extract categories and tags from an item."""
    categories = []
    tags = []
    
    for cat in item.findall('category'):
        domain = cat.get('domain', '')
        nicename = cat.get('nicename', '')
        text = extract_cdata(cat)
        
        if domain == 'category':
            categories.append(text or nicename)
        elif domain == 'post_tag':
            tags.append(text or nicename)
    
    return categories, tags


def convert_post(item, output_dir):
    """Convert a single post item to markdown."""
    # Get post type
    post_type = extract_cdata(item.find('wp:post_type', NAMESPACES))
    
    # Skip attachments and other non-post/page types if desired
    # Comment out the next lines to include all types
    if post_type not in ['post', 'page']:
        return False
    
    # Get basic post data
    title = extract_cdata(item.find('title'))
    content = extract_cdata(item.find('content:encoded', NAMESPACES))
    excerpt = extract_cdata(item.find('excerpt:encoded', NAMESPACES))
    
    # Get post meta
    post_id = extract_cdata(item.find('wp:post_id', NAMESPACES))
    post_date = extract_cdata(item.find('wp:post_date', NAMESPACES))
    post_modified = extract_cdata(item.find('wp:post_modified', NAMESPACES))
    post_status = extract_cdata(item.find('wp:status', NAMESPACES))
    post_name = extract_cdata(item.find('wp:post_name', NAMESPACES))
    link = extract_cdata(item.find('link'))
    creator = extract_cdata(item.find('dc:creator', NAMESPACES))
    
    # Get categories and tags
    categories, tags = extract_categories(item)
    
    # Get comments
    comments = extract_comments(item)
    
    # Convert content to markdown
    md_content = html_to_markdown(content)
    
    # Create filename
    date_obj = parse_date(post_date)
    if date_obj:
        date_prefix = date_obj.strftime('%Y-%m-%d')
    else:
        date_prefix = 'unknown'
    
    safe_title = clean_filename(title)
    if post_name and not safe_title:
        safe_title = clean_filename(post_name)
    
    filename = f"{date_prefix}-{safe_title}.md"
    filepath = os.path.join(output_dir, filename)
    
    # Handle duplicates
    counter = 1
    base_filepath = filepath
    while os.path.exists(filepath):
        name, ext = os.path.splitext(base_filepath)
        filepath = f"{name}-{counter}{ext}"
        counter += 1
    
    # Build markdown content
    lines = []
    
    # Frontmatter
    lines.append('---')
    escaped_title = title.replace('"', '\\"')
    lines.append(f'title: "{escaped_title}"')
    lines.append(f'date: {post_date}')
    if post_modified and post_modified != post_date:
        lines.append(f'modified: {post_modified}')
    lines.append(f'status: {post_status}')
    lines.append(f'type: {post_type}')
    lines.append(f'author: {creator}')
    if link:
        lines.append(f'original_url: {link}')
    if post_id:
        lines.append(f'post_id: {post_id}')
    if categories:
        lines.append(f'categories: [{", ".join(categories)}]')
    if tags:
        lines.append(f'tags: [{", ".join(tags)}]')
    if comments:
        lines.append(f'comment_count: {len(comments)}')
    lines.append('---')
    lines.append('')
    
    # Post content
    if excerpt:
        lines.append(f'*{html_to_markdown(excerpt)}*')
        lines.append('')
    
    lines.append(md_content)
    lines.append('')
    
    # Comments section
    if comments:
        lines.append('---')
        lines.append('')
        lines.append(f'## Comments ({len(comments)})')
        lines.append('')
        
        # Sort comments by date
        comments.sort(key=lambda x: x['date'] or '')
        
        for comment in comments:
            lines.append('---')
            lines.append('')
            
            # Comment header
            author_str = comment['author'] or 'Anonymous'
            if comment['url']:
                author_str = f"[{author_str}]({comment['url']})"
            
            date_str = comment['date'] or 'Unknown date'
            
            lines.append(f"**{author_str}** - *{date_str}*")
            lines.append('')
            
            # Comment content
            comment_md = html_to_markdown(comment['content'])
            # Indent comment content
            if comment_md:
                indented = '\n'.join('> ' + line for line in comment_md.split('\n'))
                lines.append(indented)
            lines.append('')
    
    # Write file
    with open(filepath, 'w', encoding='utf-8') as f:
        f.write('\n'.join(lines))
    
    return True


def main():
    import argparse
    
    parser = argparse.ArgumentParser(
        description='Convert WordPress XML export to Markdown files'
    )
    parser.add_argument(
        'input_file',
        help='WordPress XML export file'
    )
    parser.add_argument(
        '-o', '--output',
        default='posts',
        help='Output directory (default: posts)'
    )
    parser.add_argument(
        '--include-drafts',
        action='store_true',
        help='Include draft posts'
    )
    parser.add_argument(
        '--include-pages',
        action='store_true',
        help='Include pages (not just posts)'
    )
    
    args = parser.parse_args()
    
    # Create output directory
    output_dir = Path(args.output)
    output_dir.mkdir(parents=True, exist_ok=True)
    
    # Parse XML
    print(f"Parsing {args.input_file}...")
    
    # Use iterparse for memory-efficient parsing of large files
    context = ET.iterparse(args.input_file, events=('end',))
    context = iter(context)
    event, root = next(context)
    
    post_count = 0
    processed_count = 0
    
    for event, elem in context:
        if elem.tag == 'item':
            post_count += 1
            
            # Get post status
            status = extract_cdata(elem.find('wp:status', NAMESPACES))
            post_type = extract_cdata(elem.find('wp:post_type', NAMESPACES))
            
            # Skip drafts unless requested
            if status == 'draft' and not args.include_drafts:
                elem.clear()
                continue
            
            # Skip pages unless requested
            if post_type == 'page' and not args.include_pages:
                elem.clear()
                continue
            
            if convert_post(elem, output_dir):
                processed_count += 1
                if processed_count % 10 == 0:
                    print(f"  Processed {processed_count} posts...")
            
            # Clear element to free memory
            elem.clear()
            root.clear()
    
    print(f"\nDone! Processed {processed_count} posts/pages.")
    print(f"Output directory: {output_dir.absolute()}")


if __name__ == '__main__':
    main()
