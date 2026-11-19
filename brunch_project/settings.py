from pathlib import Path
from configparser import ConfigParser

BASE_DIR = Path(__file__).resolve().parent.parent


# Cheie pentru dezvoltare locala.
SECRET_KEY = 'django-insecure-buq_b)qojjcai^nvy0i1pf2gnd0#*tp#d@t0!(_mc*dxoz(^er'

DEBUG = True

ALLOWED_HOSTS = []


# Aplicatii si middleware

INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'brunch',
]

MIDDLEWARE = [
    'brunch.middleware.IPClientMiddleware',
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'brunch_project.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'brunch.context_processors.date_firma',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]

WSGI_APPLICATION = 'brunch_project.wsgi.application'


# Baza de date

config = ConfigParser()
config.read(BASE_DIR / 'database.ini')
baza = config['database']

DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.postgresql',
        'NAME': baza['name'],
        'USER': baza['user'],
        'PASSWORD': baza['password'],
        'HOST': baza['host'],
        'PORT': baza['port'],
    }
}


# Validarea parolelor

AUTH_PASSWORD_VALIDATORS = [
    {
        'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator',
    },
]


# Limba si fusul orar

LANGUAGE_CODE = 'ro'

TIME_ZONE = 'Europe/Bucharest'

USE_I18N = True

USE_TZ = True


# Fisiere statice

STATIC_URL = 'static/'


DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'


# Datele firmei
FIRMA = {
    "nume": "Brunch & Bloom",
    "an_infiintare": 2026,
    "telefon": "0747539299",
    "adresa": "București - Strada Gurmanzilor nr.53",
    "email": "contact@brunch-bloom.com",
    "specific": "Brunch și late breakfast",
}


# Imagini incarcate din admin
MEDIA_URL = '/media/'
MEDIA_ROOT = BASE_DIR / 'media'
