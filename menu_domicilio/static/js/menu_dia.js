// Menú del día (Catalogo/menu_dia.html)
// Se pulsa una tarjeta para seleccionarla o quitarla, respetando lo que incluye el menú:
//  - hasta 2 platos entre primeros y segundos (con + se puede pedir dos veces el mismo)
//  - 1 postre y 1 bebida (si se pulsa otro, se cambia por el anterior)
// "Sin ..." deja la categoría vacía. El precio es cerrado; se enseña cuánto se ahorra frente a la carta.

const CATEGORIAS = [
  ['PRIMERO', 'Primero', 'Primeros'],
  ['SEGUNDO', 'Segundo', 'Segundos'],
  ['POSTRE', 'Postre', 'Postres'],
  ['BEBIDA', 'Bebida', 'Bebidas']
];

const formulario = document.querySelector('#form-menu');
const secciones = formulario.querySelectorAll('.seccion');
const tarjetas = formulario.querySelectorAll('.opcion-menu.plato');
const textoCombo = document.querySelector('#combo-elegido');
const textoAhorro = document.querySelector('#ahorro');
const botonMenu = document.querySelector('#boton-menu');
const precioMenu = parseFloat(formulario.dataset.precioMenu);

// Máximo de cada grupo (vienen del servidor en atributos data-)
const LIMITES = {
  principal: parseInt(formulario.dataset.maxPrincipal, 10),
  postre: parseInt(formulario.dataset.maxPostre, 10),
  bebida: parseInt(formulario.dataset.maxBebida, 10)
};

function cantidad(tarjeta) {
  return parseInt(tarjeta.querySelector('input').value, 10) || 0;
}

function maximo(tarjeta) {
  return parseInt(tarjeta.querySelector('input').dataset.max, 10) || 0;
}

function ponerCantidad(tarjeta, valor) {
  tarjeta.querySelector('input').value = Math.max(0, Math.min(valor, maximo(tarjeta)));
}

// Unidades elegidas en un grupo (principal, postre o bebida)
function totalGrupo(grupo) {
  let total = 0;
  tarjetas.forEach(t => { if (t.dataset.grupo === grupo) total += cantidad(t); });
  return total;
}

// Aviso breve en la barra cuando se intenta pasar del límite
function avisarLimite() {
  textoCombo.textContent = 'Ya tienes 2 platos entre primeros y segundos. Quita uno para elegir otro.';
  textoCombo.classList.add('aviso-limite');
  setTimeout(() => {
    textoCombo.classList.remove('aviso-limite');
    actualizarPedido();
  }, 1800);
}

// Repinta las tarjetas, el resumen, el ahorro y el botón
function actualizarPedido() {
  const conteo = {};
  let porSeparado = 0;

  secciones.forEach(seccion => {
    let enSeccion = 0;
    seccion.querySelectorAll('.opcion-menu.plato').forEach(tarjeta => {
      const n = cantidad(tarjeta);
      const lleno = totalGrupo(tarjeta.dataset.grupo) >= LIMITES[tarjeta.dataset.grupo];
      tarjeta.classList.toggle('seleccionado', n > 0);
      tarjeta.setAttribute('aria-checked', n > 0 ? 'true' : 'false');
      // En primeros y segundos, con 2 ya elegidos el resto queda apagado
      tarjeta.classList.toggle('bloqueado', n === 0 && lleno && tarjeta.dataset.grupo === 'principal');

      const selector = tarjeta.querySelector('.selector-cantidad');
      if (selector) {
        selector.hidden = n === 0;
        selector.querySelector('.cantidad-valor').textContent = n;
        selector.querySelector('.cantidad-mas').disabled = lleno || n >= maximo(tarjeta);
      }
      if (n > 0) {
        enSeccion += n;
        porSeparado += n * parseFloat(tarjeta.querySelector('input').dataset.precio);
      }
    });
    seccion.querySelector('.opcion-sin').classList.toggle('seleccionado', enSeccion === 0);
    if (enSeccion) conteo[seccion.dataset.categoria] = enSeccion;
  });

  const principales = totalGrupo('principal');
  if (Object.keys(conteo).length > 0) {
    const partes = [];
    CATEGORIAS.forEach(([clave, singular, plural]) => {
      const n = conteo[clave];
      if (n) partes.push(n + ' ' + (n === 1 ? singular : plural));
    });
    textoCombo.textContent = 'Tu menú: ' + partes.join(' + ') +
      (principales === 0 ? ' · Añade al menos un primero o un segundo.' : '');
  } else {
    textoCombo.textContent = 'Elige al menos un primero o un segundo.';
  }

  // Ahorro frente a pedir los mismos platos sueltos en la carta
  const ahorro = porSeparado - precioMenu;
  textoAhorro.hidden = ahorro <= 0;
  if (ahorro > 0) {
    textoAhorro.innerHTML = '<s>' + porSeparado.toFixed(2).replace('.', ',') + ' €</s> por separado · ¡Te ahorras ' + ahorro.toFixed(2).replace('.', ',') + ' €!';
  }

  if (botonMenu) botonMenu.disabled = principales === 0;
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
    seccion.querySelectorAll('.opcion-menu.plato').forEach(t => ponerCantidad(t, 0));
    actualizarPedido();
  });
});

tarjetas.forEach(tarjeta => {
  const grupo = tarjeta.dataset.grupo;

  alPulsar(tarjeta, () => {
    if (cantidad(tarjeta) > 0) {
      ponerCantidad(tarjeta, 0);                       // ya estaba elegido: se quita
    } else if (totalGrupo(grupo) < LIMITES[grupo]) {
      ponerCantidad(tarjeta, 1);                       // hay hueco: se elige
    } else if (LIMITES[grupo] === 1) {
      // Postre o bebida: se cambia el que había por este
      tarjetas.forEach(t => { if (t.dataset.grupo === grupo) ponerCantidad(t, 0); });
      ponerCantidad(tarjeta, 1);
    } else {
      avisarLimite();                                  // ya hay 2 entre primeros y segundos
      return;
    }
    actualizarPedido();
  });

  const selector = tarjeta.querySelector('.selector-cantidad');
  if (selector) {
    // Botones + y − (sin que el clic llegue a la tarjeta)
    selector.querySelector('.cantidad-mas').addEventListener('click', evento => {
      evento.stopPropagation();
      if (totalGrupo(grupo) < LIMITES[grupo]) ponerCantidad(tarjeta, cantidad(tarjeta) + 1);
      actualizarPedido();
    });
    selector.querySelector('.cantidad-menos').addEventListener('click', evento => {
      evento.stopPropagation();
      ponerCantidad(tarjeta, cantidad(tarjeta) - 1);
      actualizarPedido();
    });
  }
});

actualizarPedido();
