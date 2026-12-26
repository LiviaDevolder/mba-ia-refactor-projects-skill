import logging

from app_factory import create_app

logging.basicConfig(level=logging.INFO, format='%(asctime)s %(levelname)s %(name)s: %(message)s')
app = create_app()

if __name__ == '__main__':
    settings = app.config['SETTINGS']
    app.run(host=settings.HOST, port=settings.PORT, debug=settings.DEBUG)
