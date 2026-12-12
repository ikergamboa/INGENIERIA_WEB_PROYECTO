// Pedido de platos sueltos desde la carta (Catalogo/menus.html)
// Botones + / − en cada plato, resumen con el total y comprobación antes de enviar el formulario.

const formCarta = document.querySelector('#form-carta');
const resumenCarta = document.querySelector('#resumen-carta');
const botonCarta = document.querySelector('#boton-carta');
const fechaEntrega = document.querySelector('#fecha-entrega');
const selectores = formCarta.querySelectorAll('.selector-carta');

// Repinta cantidades, tarjetas seleccionadas, total y estado del botón
function actualizarCarta() {
  let unidades = 0;
  let total = 0;

  selectores.forEach(selector => {
    const input = selector.querySelector('input');
    const n = parseInt(input.value, 10) || 0;
    const maximo = parseInt(input.dataset.max, 10) || 0;

    selector.querySelector('.cantidad-valor').textContent = n;
    selector.querySelector('.cantidad-menos').disabled = n <= 0;
    selector.querySelector('.cantidad-mas').disabled = n >= maximo;
    selector.closest('.plato').classList.toggle('plato-elegido', n > 0);

    unidades += n;
    total += n * parseFloat(input.dataset.precio);
  });

  if (unidades > 0) {
    resumenCarta.textContent = unidades + (unidades === 1 ? ' plato' : ' platos') +
      ' · Total: ' + total.toFixed(2).replace('.', ',') + ' €';
  } else {
    resumenCarta.textContent = 'Añade platos con el botón +.';
  }
  botonCarta.disabled = unidades === 0;
}

selectores.forEach(selector => {
  const input = selector.querySelector('input');
  const maximo = parseInt(input.dataset.max, 10) || 0;

  selector.querySelector('.cantidad-mas').addEventListener('click', () => {
    input.value = Math.min((parseInt(input.value, 10) || 0) + 1, maximo);
    actualizarCarta();
  });
  selector.querySelector('.cantidad-menos').addEventListener('click', () => {
    input.value = Math.max((parseInt(input.value, 10) || 0) - 1, 0);
    actualizarCarta();
  });
});

// Antes de enviar: al menos un plato y una fecha de entrega que no sea anterior a hoy
formCarta.addEventListener('submit', evento => {
  const hayPlatos = [...selectores].some(s => (parseInt(s.querySelector('input').value, 10) || 0) > 0);
  if (!hayPlatos) {
    evento.preventDefault();
    resumenCarta.textContent = 'Elige al menos un plato antes de pedir.';
    return;
  }
  if (!fechaEntrega.value || fechaEntrega.value < fechaEntrega.min) {
    evento.preventDefault();
    resumenCarta.textContent = 'Elige una fecha de entrega de hoy en adelante.';
    fechaEntrega.focus();
  }
});

actualizarCarta();
