// Menú del día (Catalogo/menu_dia.html)
// Se pulsa una tarjeta para seleccionarla o quitarla. Se pueden marcar varias de la misma categoría.
// "Sin ..." deja la categoría vacía. Con + y − se piden varias unidades del mismo plato.

// Nombres de cada categoría en singular y plural, en el orden en que se muestran
const CATEGORIAS = [
  ['PRIMERO', 'Primero', 'Primeros'],
  ['SEGUNDO', 'Segundo', 'Segundos'],
  ['POSTRE', 'Postre', 'Postres'],
  ['BEBIDA', 'Bebida', 'Bebidas']
];

const secciones = document.querySelectorAll('#form-menu .seccion');
const textoCombo = document.querySelector('#combo-elegido');
const botonMenu = document.querySelector('#boton-menu');

// Cantidad elegida de un plato (0 = no seleccionado)
function cantidad(tarjeta) {
  return parseInt(tarjeta.querySelector('input').value, 10) || 0;
}

function maximo(tarjeta) {
  return parseInt(tarjeta.querySelector('input').dataset.max, 10) || 0;
}

// Cambia la cantidad de un plato (entre 0 y su máximo) y repinta todo
function ponerCantidad(tarjeta, valor) {
  valor = Math.max(0, Math.min(valor, maximo(tarjeta)));
  tarjeta.querySelector('input').value = valor;
  actualizarPedido();
}

// Repinta las tarjetas, el resumen y el botón
function actualizarPedido() {
  const conteo = {};
  let total = 0;
  let unidades = 0;

  secciones.forEach(seccion => {
    const categoria = seccion.dataset.categoria;
    let enSeccion = 0;

    seccion.querySelectorAll('.opcion-menu.plato').forEach(tarjeta => {
      const n = cantidad(tarjeta);
      const selector = tarjeta.querySelector('.selector-cantidad');
      tarjeta.classList.toggle('seleccionado', n > 0);
      tarjeta.setAttribute('aria-checked', n > 0 ? 'true' : 'false');
      selector.hidden = n === 0;
      selector.querySelector('.cantidad-valor').textContent = n;
      selector.querySelector('.cantidad-mas').disabled = n >= maximo(tarjeta);

      if (n > 0) {
        enSeccion += n;
        total += n * parseFloat(tarjeta.querySelector('input').dataset.precio);
      }
    });

    // "Sin ..." aparece marcado cuando no hay nada elegido en esa categoría
    seccion.querySelector('.opcion-sin').classList.toggle('seleccionado', enSeccion === 0);
    if (enSeccion) conteo[categoria] = enSeccion;
    unidades += enSeccion;
  });

  if (unidades > 0) {
    const partes = [];
    CATEGORIAS.forEach(([clave, singular, plural]) => {
      const n = conteo[clave];
      if (n) partes.push(n + ' ' + (n === 1 ? singular : plural));
    });
    textoCombo.textContent = 'Tu menú: ' + partes.join(' + ') + ' · Total: ' + total.toFixed(2) + ' €';
    if (botonMenu) botonMenu.disabled = false;
  } else {
    textoCombo.textContent = 'Elige al menos un plato o una bebida.';
    if (botonMenu) botonMenu.disabled = true;
  }
}

// Permite usar las tarjetas también con el teclado (Enter o espacio)
function alPulsar(elemento, accion) {
  elemento.addEventListener('click', accion);
  elemento.addEventListener('keydown', evento => {
    if (evento.target === elemento && (evento.key === 'Enter' || evento.key === ' ')) {
      evento.preventDefault();
      accion(evento);
    }
  });
}

secciones.forEach(seccion => {
  // "Sin ...": quita todos los platos de esa categoría
  alPulsar(seccion.querySelector('.opcion-sin'), () => {
    seccion.querySelectorAll('.opcion-menu.plato input').forEach(input => { input.value = 0; });
    actualizarPedido();
  });

  seccion.querySelectorAll('.opcion-menu.plato').forEach(tarjeta => {
    // Pulsar la tarjeta: la selecciona (1 unidad) o la quita
    alPulsar(tarjeta, () => ponerCantidad(tarjeta, cantidad(tarjeta) > 0 ? 0 : 1));

    // Botones + y − (sin que el clic llegue a la tarjeta)
    tarjeta.querySelector('.cantidad-mas').addEventListener('click', evento => {
      evento.stopPropagation();
      ponerCantidad(tarjeta, cantidad(tarjeta) + 1);
    });
    tarjeta.querySelector('.cantidad-menos').addEventListener('click', evento => {
      evento.stopPropagation();
      ponerCantidad(tarjeta, cantidad(tarjeta) - 1);
    });
  });
});

actualizarPedido();
