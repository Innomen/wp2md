# wp2md - WordPress to Markdown Converter

A Python tool to convert WordPress XML export files (WXR) to individual Markdown files. Each file contains the post content along with all its comments.

## Features

- 📝 Converts WordPress posts and pages to Markdown
- 💬 Includes comments with threaded structure
- 📊 YAML frontmatter with metadata (title, date, categories, tags, etc.)
- 🔗 HTML to Markdown conversion
- 💾 Memory-efficient parsing for large exports
- 🎛️ Filter by post status (published/drafts) and type (posts/pages)

## Installation

No installation required. Just download `wp2md.py` and run it with Python 3.

```bash
git clone https://github.com/YOUR_USERNAME/wp2md.git
cd wp2md
```

## Usage

### Basic Usage

```bash
python3 wp2md.py wordpress-export.xml
```

### Options

```bash
# Specify output directory
python3 wp2md.py wordpress-export.xml -o my_posts

# Include draft posts
python3 wp2md.py wordpress-export.xml --include-drafts

# Include pages (not just posts)
python3 wp2md.py wordpress-export.xml --include-pages

# Combined options
python3 wp2md.py wordpress-export.xml -o output --include-drafts --include-pages
```

### Getting Your WordPress Export

1. Log in to your WordPress admin dashboard
2. Go to **Tools → Export**
3. Select **All content**
4. Click **Download Export File**

## Output Format

Each Markdown file includes:

### Frontmatter
```yaml
---
title: "Your Post Title"
date: 2023-01-15 10:30:00
status: publish
type: post
author: username
original_url: https://yoursite.com/post-slug/
post_id: 123
categories: [Category1, Category2]
tags: [tag1, tag2]
comment_count: 5
---
```

### Content
The post content converted from HTML to Markdown.

### Comments Section
```markdown
## Comments (5)

---

**Author Name** - *2023-01-15 11:00:00*

> Comment content here...

---

**Another Author** - *2023-01-16 09:15:00*

> Another comment...
```

## Filename Format

Files are named with the pattern:
```
YYYY-MM-DD-Post-Title.md
```

Example:
```
2023-01-15-My-First-Post.md
```

## Requirements

- Python 3.6+
- No external dependencies (uses only standard library)

## License

MIT License - see [LICENSE](LICENSE) file

## Contributing

Contributions welcome! Please feel free to submit issues or pull requests.

## Credits

Created for converting WordPress exports to a more portable, future-proof format.
