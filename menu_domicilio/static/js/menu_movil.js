// Menú de la cabecera en pantallas pequeñas (templates/base.html):
// el botón ☰ abre y cierra la navegación. Va dentro de un bloque { } para que sus variables
// no choquen con las de los scripts de cada página.
{
  const cabecera = document.querySelector('header');
  const boton = document.querySelector('.menu-boton');

  if (cabecera && boton) {
    boton.addEventListener('click', () => {
      const abierto = cabecera.classList.toggle('menu-abierto');
      boton.setAttribute('aria-expanded', abierto ? 'true' : 'false');
      boton.setAttribute('aria-label', abierto ? 'Cerrar menú' : 'Abrir menú');
      boton.textContent = abierto ? '✕' : '☰';
    });
  }
}
