// Panel de Cocina (gestion/panel_cocina.html) - AJAX con fetch()
// - Botones + / − del stock: PATCH con JSON {"cambio": 1 | -1} y se pinta el stock que devuelve el servidor.
// - Enlace "Borrar": DELETE y, si el servidor responde ok, la fila desaparece con un efecto de fundido.
// En ningún caso se recarga la página.

const tabla = document.querySelector('#tabla-platos');
const mensaje = document.querySelector('#mensaje-panel');
const csrfToken = document.querySelector('input[name="csrfmiddlewaretoken"]').value;

// Muestra un aviso encima de la tabla (solo se usa para los errores, en rojo)
function avisar(texto, esError) {
  mensaje.textContent = texto;
  mensaje.classList.remove('oculto');
  mensaje.classList.toggle('mensaje-error', esError);
}

// Si la operación ha ido bien no mostramos aviso: quitamos el de un error anterior, si lo había
function ocultarAviso() {
  mensaje.classList.add('oculto');
}

// Envía una petición AJAX con JSON y devuelve la respuesta del servidor ya convertida a objeto
async function peticionJSON(url, metodo, datos) {
  const respuesta = await fetch(url, {
    method: metodo,
    headers: {
      'Content-Type': 'application/json',
      'X-CSRFToken': csrfToken,          // Django exige el token CSRF en PATCH y DELETE
      'X-Requested-With': 'XMLHttpRequest'
    },
    body: datos ? JSON.stringify(datos) : null
  });
  let json;
  try {
    json = await respuesta.json();
  } catch (e) {
    json = { ok: false, error: 'Respuesta no válida del servidor.' };
  }
  if (!respuesta.ok || !json.ok) {
    throw new Error(json.error || 'No se ha podido completar la operación.');
  }
  return json;
}

// Update: sumar o restar una unidad de stock
async function cambiarStock(fila, cambio) {
  const botones = fila.querySelectorAll('.stock-ajax button');
  botones.forEach(b => { b.disabled = true; });   // evitamos dobles clics mientras llega la respuesta
  try {
    const json = await peticionJSON(fila.dataset.urlStock, 'PATCH', { cambio: cambio });
    const valor = fila.querySelector('.stock-valor');
    valor.textContent = json.num_disponible;
    // Pequeño efecto para que se note el cambio
    valor.classList.remove('stock-cambiado');
    void valor.offsetWidth;
    valor.classList.add('stock-cambiado');
    ocultarAviso();
  } catch (error) {
    avisar(error.message, true);
  } finally {
    const actual = parseInt(fila.querySelector('.stock-valor').textContent, 10) || 0;
    fila.querySelector('.stock-mas').disabled = false;
    fila.querySelector('.stock-menos').disabled = actual <= 0;
  }
}

// Delete: borrar el plato tras pedir confirmación
async function borrarPlato(fila) {
  if (!window.confirm('¿Seguro que quieres eliminar el plato "' + fila.dataset.nombre + '"?')) {
    return;
  }
  try {
    const json = await peticionJSON(fila.dataset.urlBorrar, 'DELETE');
    fila.classList.add('fila-borrada');                 // efecto de fundido (CSS)
    setTimeout(() => {
      fila.remove();
      // Si ya no quedan platos, enseñamos el mensaje de tabla vacía
      if (!tabla.querySelector('tr[data-id]')) {
        document.querySelector('#fila-vacia').classList.remove('oculto');
      }
    }, 400);
    ocultarAviso();
  } catch (error) {
    avisar(error.message, true);
  }
}

// Un solo escuchador para toda la tabla (delegación de eventos)
tabla.addEventListener('click', evento => {
  const fila = evento.target.closest('tr[data-id]');
  if (!fila) return;

  if (evento.target.closest('.stock-mas')) {
    cambiarStock(fila, 1);
  } else if (evento.target.closest('.stock-menos')) {
    cambiarStock(fila, -1);
  } else if (evento.target.closest('.accion-borrar')) {
    evento.preventDefault();   // no seguimos el enlace: borramos por AJAX
    borrarPlato(fila);
  }
});
