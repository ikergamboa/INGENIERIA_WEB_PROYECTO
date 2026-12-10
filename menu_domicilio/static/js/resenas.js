// Flechas del carrusel de reseñas: desplazan la lista una tarjeta a la izquierda o a la derecha.
const lista = document.querySelector('.resenas-lista');

document.querySelectorAll('.resenas-flecha').forEach(function (boton) {
    boton.addEventListener('click', function () {
        const tarjeta = lista.querySelector('.resena');
        const paso = tarjeta.offsetWidth + 20;   // ancho de una tarjeta + hueco entre tarjetas
        lista.scrollBy({ left: paso * Number(boton.dataset.dir) });
    });
});
