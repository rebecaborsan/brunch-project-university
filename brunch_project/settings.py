import os
import secrets
from pathlib import Path
from configparser import ConfigParser

from django.contrib.messages import constants as mesaje

BASE_DIR = Path(__file__).resolve().parent.parent


# Cheia locala ramane aceeasi intre porniri.
SECRET_KEY = os.getenv('BRUNCH_SECRET_KEY')
if not SECRET_KEY:
    cale_cheie = BASE_DIR / '.cheie_django'
    try:
        with open(cale_cheie, 'x', encoding='utf-8',
                  opener=lambda cale, flags: os.open(cale, flags, 0o600)) as fisier:
            fisier.write(secrets.token_urlsafe(64))
    except FileExistsError:
        pass
    SECRET_KEY = cale_cheie.read_text(encoding='utf-8').strip()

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
    'django.contrib.sitemaps',
    'brunch',
]

MIDDLEWARE = [
    'brunch.middleware.IPClientMiddleware',
    'brunch.sql_jurnal.JurnalSQLMiddleware',
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'brunch.middleware.StareContMiddleware',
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
                'brunch.context_processors.categorii',
                'brunch.context_processors.relatii_clienti',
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

STOC_MIN = 5
PROD_PER_PAG = 6
PRODUSE_SIMILARE = 3

MESSAGE_LEVEL = mesaje.DEBUG

AUTH_USER_MODEL = 'brunch.User'
LOGIN_URL = 'brunch:login'

EMAIL_BACKEND = os.getenv('BRUNCH_EMAIL_BACKEND', 'django.core.mail.backends.filebased.EmailBackend')
EMAIL_FILE_PATH = BASE_DIR / 'emailuri_locale'
if EMAIL_BACKEND == 'django.core.mail.backends.filebased.EmailBackend':
    EMAIL_FILE_PATH.mkdir(exist_ok=True, mode=0o700)
EMAIL_HOST = os.getenv('BRUNCH_EMAIL_HOST', 'localhost')
EMAIL_PORT = int(os.getenv('BRUNCH_EMAIL_PORT', '587'))
EMAIL_HOST_USER = os.getenv('BRUNCH_EMAIL_HOST_USER', '')
EMAIL_HOST_PASSWORD = os.getenv('BRUNCH_EMAIL_HOST_PASSWORD', '')
EMAIL_USE_TLS = os.getenv('BRUNCH_EMAIL_USE_TLS', '1') == '1'
EMAIL_TIMEOUT = 10
DEFAULT_FROM_EMAIL = os.getenv('BRUNCH_FROM_EMAIL', 'Brunch & Bloom <noreply@brunch-bloom.example>')
SERVER_EMAIL = DEFAULT_FROM_EMAIL
EMAIL_SUBJECT_PREFIX = ""
ADMINS = [
    ('Administrator tehnic', os.getenv('BRUNCH_ADMIN_TEHNIC', 'tehnic@brunch-bloom.example')),
    ('Administrator local', os.getenv('BRUNCH_ADMIN_LOCAL', 'local@brunch-bloom.example')),
]
CONFIRMARE_ORE = 24
INCERCARI_ALERTA = 3
INCERCARI_SUSPENDARE = 5
FEREASTRA_LOGIN_MINUTE = 10
SUSPENDARE_MINUTE = 30
MAX_VIZUALIZARI = 5
MIN_VIZUALIZARI_PROMOTIE = 2

N_MAX_403 = 5

JURNALE = BASE_DIR / 'jurnale'
JURNALE.mkdir(exist_ok=True, mode=0o700)
NIVELURI = ('DEBUG', 'INFO', 'WARNING', 'ERROR', 'CRITICAL')
LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'formatters': {
        'simple': {'format': '{levelname} {message}', 'style': '{'},
        'verbose': {
            'format': '{asctime} {levelname} {name} {module}.{funcName}:{lineno} PID={process} {message}',
            'style': '{',
        },
    },
    'filters': {nivel: {'()': 'brunch.jurnale.NivelExact', 'nivel': nivel} for nivel in NIVELURI},
    'handlers': {
        'consola': {'class': 'logging.StreamHandler', 'level': 'WARNING', 'formatter': 'simple'},
        **{
            nivel: {
                'class': 'logging.handlers.WatchedFileHandler', 'level': nivel, 'filters': [nivel],
                'formatter': 'verbose', 'filename': JURNALE / f'{nivel.lower()}.log',
            } for nivel in NIVELURI
        },
    },
    'loggers': {'brunch': {'handlers': ['consola', *NIVELURI], 'level': 'DEBUG', 'propagate': False}},
}

AUTHENTICATION_BACKENDS = [
    'django.contrib.auth.backends.ModelBackend',
    'brunch.permisiuni.PermisiuniSesiune',
]

CURATA_CONTURI_LA_MINUTE = 5
EXPIRA_CONT_NECONFIRMAT_ORE = 72
NEWSLETTER_ZI = 1  # Marti, numerotare de la zero.
NEWSLETTER_ORA = '10:00'
NEWSLETTER_VECHIME_MINUTE = 60
CURATA_INCERCARI_LA_MINUTE = 20
LOTURI_ZI = 4
LOTURI_ORA = '09:00'
LOTURI_EXPIRA_IN_ZILE = 2
ARHIVA_LA_LUNI = 1
ARHIVA_ORA = '23:15'
ACCESARI_VECHI_ZILE = 30
ARHIVA_MAX_OCTETI = 5 * 1024 * 1024
ARHIVA_FOLDER = BASE_DIR / 'arhive_accesari'
PROFIL_ORA = '08:00'
PROFIL_NOTIFICARE_ZILE = 7

CACHES = {
    'default': {
        'BACKEND': 'django.core.cache.backends.db.DatabaseCache',
        'LOCATION': 'brunch_cache',
    },
}
INTERNAL_IPS = ['127.0.0.1', '::1']
VIZ_PROD = 5
CURS_EUR = '5.00'
FACTURI_FOLDER = BASE_DIR / 'temporar-facturi'
