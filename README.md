## Instalación

Crea el entorno:

bash
python -m venv .venv


Activa el entorno en macOS o Linux:

bash
source .venv/bin/activate


En Windows (PowerShell):

powershell
.venv\Scripts\Activate.ps1


Instala las dependencias y arranca la aplicación:

bash
python -m pip install -r requirements.txt
cd menu_domicilio
python manage.py migrate
python manage.py runserver


Abre http://127.0.0.1:8000/ en el navegador. 
