# Luke Blackman - Personal Website

A Django-powered personal portfolio and blog website that generates static HTML using django-distill.

## Features

- Blog with posts, tags, and featured images
- Photo gallery with albums
- Static pages (About, Contact)
- Static site generation for deployment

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

## Configuration

Environment variables (set in `.env`):

| Variable | Description | Default |
|----------|-------------|---------|
| `SECRET_KEY` | Django secret key | (required) |
| `DEBUG` | Enable debug mode | `False` |
| `ALLOWED_HOSTS` | Comma-separated list of allowed hosts | `""` |

## Project Structure

```
django-test/
├── blog/           # Blog app (posts, tags)
├── core/           # Shared utilities
├── gallery/        # Photo gallery app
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

## License

All rights reserved.
