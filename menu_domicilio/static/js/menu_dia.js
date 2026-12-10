// Combos del menú del día (Catalogo/menu_dia.html)

// Combos permitidos: P = primero, S = segundo, Po = postre
const COMBOS = {
  'P+S+Po': 'Primero + Segundo + Postre',
  'P+Po': 'Primero + Postre',
  'P+S': 'Primero + Segundo',
  'S+Po': 'Segundo + Postre',
  'P': 'Primero',
  'S': 'Segundo'
};

// 1. Seleccionamos los radios, el texto del combo y el botón
const opciones = document.querySelectorAll('#form-menu input[type="radio"]');
const textoCombo = document.querySelector('#combo-elegido');
const botonMenu = document.querySelector('#boton-menu');

// 2. Devuelve el plato marcado de una categoría (o null si se ha elegido "Sin ...")
function elegido(campo) {
  const marcado = document.querySelector('input[name="' + campo + '"]:checked');
  if (marcado && marcado.value !== '') {
    return marcado;
  }
  return null;
}

// 3. Cada vez que cambia algo, calculamos el combo y activamos o no el botón
function actualizarCombo() {
  const primero = elegido('primero');
  const segundo = elegido('segundo');
  const postre = elegido('postre');

  const partes = [];
  if (primero) partes.push('P');
  if (segundo) partes.push('S');
  if (postre) partes.push('Po');
  const clave = partes.join('+');

  // Marcamos visualmente la tarjeta elegida
  opciones.forEach(opcion => {
    opcion.closest('.opcion-menu').classList.toggle('seleccionado', opcion.checked);
  });

  if (COMBOS[clave]) {
    let total = 0;
    [primero, segundo, postre].forEach(plato => {
      if (plato) total += parseFloat(plato.dataset.precio);
    });
    textoCombo.textContent = 'Combo: ' + COMBOS[clave] + ' · Total: ' + total.toFixed(2) + ' €';
    if (botonMenu) botonMenu.disabled = false;
  } else {
    textoCombo.textContent = clave === 'Po'
      ? 'El postre solo no es un combo: añade un primero o un segundo.'
      : 'Elige al menos un primero o un segundo.';
    if (botonMenu) botonMenu.disabled = true;
  }
}

opciones.forEach(opcion => {
  opcion.addEventListener('change', actualizarCombo);
});

actualizarCombo();
