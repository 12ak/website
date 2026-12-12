# Luke Blackman - Personal Website

A Django-powered personal portfolio and blog website that generates static HTML using django-distill.

## Features

- Blog with posts, tags, and featured images
- Photo gallery with albums
- Static pages (About, Contact)
- Static site generation for deployment
- **Optimized images**: Automatic WebP generation with responsive variants (thumbnail, medium, large)

## Requirements

- Python 3.12+
- Django 6.0+

## Setup

1. Clone the repository:
   ```bash
   git clone <repository-url>
   cd django-test
   ```

2. Create a virtual environment:
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

4. Copy the environment file and configure:
   ```bash
   cp .env.example .env
   # Edit .env with your settings
   ```

5. Run migrations:
   ```bash
   python manage.py migrate
   ```

6. Create a superuser:
   ```bash
   python manage.py createsuperuser
   ```

7. Run the development server:
   ```bash
   python manage.py runserver
   ```

## Development

### Running Tests
```bash
python manage.py test
```

### Linting
```bash
ruff check .
```

### Generate Static Site
```bash
python manage.py distill-local dist --force
```

## Image Optimization

The site automatically generates optimized WebP versions of all uploaded images at multiple sizes for responsive loading:

| Size | Max Height | Use Case |
|------|------------|----------|
| Thumbnail | 400px | Gallery previews, thumbnails |
| Medium | 800px | Mobile devices, smaller screens |
| Large/Full | 1200px | Desktop, full-size viewing |

### Generating WebP Variants

#### Via Management Command

```bash
# Generate variants for all photos (gallery + pages)
python manage.py generate_webp_variants

# Force regenerate even if variants already exist
python manage.py generate_webp_variants --force

# Only process gallery photos
python manage.py generate_webp_variants --gallery-only

# Only process page photos
python manage.py generate_webp_variants --pages-only
```

#### Via Django Admin

1. **For individual photos**: Go to Gallery > Photos, select the photos you want to process, and choose "Generate WebP variants for selected photos" from the actions dropdown.

2. **For entire albums**: Go to Gallery > Albums, select the albums, and choose "Generate WebP variants for all photos in selected albums" from the actions dropdown.

3. **For page photos**: Go to Pages > Page photos, select the photos, and choose "Generate WebP variants for selected photos" from the actions dropdown.

The admin list views also show a "WebP" column indicating whether variants have been generated for each photo.

### How It Works

When a photo is saved (either uploaded or re-saved), the `ImageResizeMixin` automatically:

1. Resizes the original image to max 1200px height (if larger)
2. Generates a full-size WebP version
3. Generates a medium WebP version (800px height)
4. Generates a thumbnail WebP version (400px height)

Templates use `<picture>` elements with `srcset` to serve the appropriate size based on the user's viewport.

## Configuration

Environment variables (set in `.env`):

| Variable | Description | Default |
|----------|-------------|---------|
| `SECRET_KEY` | Django secret key | (required) |
| `DEBUG` | Enable debug mode | `False` |
| `ALLOWED_HOSTS` | Comma-separated list of allowed hosts | `""` |

## Project Structure

```
12ak.website/
├── blog/           # Blog app (posts, tags)
├── core/           # Shared utilities (ImageResizeMixin, etc.)
├── gallery/        # Photo gallery app
│   └── management/commands/
│       ├── generate_webp_variants.py  # Batch WebP generation
│       └── update_photo_dimensions.py # Update image dimensions
├── pages/          # Static pages app
├── website/        # Main project settings
├── templates/      # Global templates
├── static/         # Static assets
└── dist/           # Generated static site
```

## Deployment

To publish the site to GitHub Pages:

```bash
make distill
npm run deploy
```

The CI pipeline automatically generates a static site artifact on every push to main. The `dist/` directory can be deployed to any static hosting service (Netlify, GitHub Pages, S3, etc.).

## Performance Features

- **WebP images**: 30-50% smaller than JPEG with similar quality
- **Responsive images**: Serves appropriate size based on viewport
- **Lazy loading**: Images below the fold load on scroll
- **Deferred analytics**: Google Analytics loads after user interaction
- **Cache busting**: Static files use hashed filenames in production
- **Preconnect hints**: Faster loading of external resources


## Default Credentials

Username: admin
Password: admin

Run development server:
source venv/bin/activate.fish
python3 manage.py runserver


## License

All rights reserved.
