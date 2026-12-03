// Filtro de platos por categoría en el catálogo (Catalogo/menus.html)

// 1. Seleccionamos los botones y las tarjetas de platos
const botones = document.querySelectorAll('.filtro');
const platos = document.querySelectorAll('.seccion');   // cada sección lleva su clase cat-CATEGORIA

// 2. A cada botón le ponemos un "escuchador" de clic
botones.forEach(boton => {
  boton.addEventListener('click', () => {
    const categoria = boton.value;   // PRIMERO, SEGUNDO, POSTRE, BEBIDA o TODOS

    // 3. Marcamos el botón pulsado y desmarcamos el resto
    botones.forEach(b => b.classList.remove('activo'));
    boton.classList.add('activo');

    // 4. Enseñamos o escondemos cada tarjeta
    platos.forEach(plato => {
      if (categoria === 'TODOS' || plato.classList.contains('cat-' + categoria)) {
        plato.classList.remove('oculto');
      } else {
        plato.classList.add('oculto');
      }
    });
  });
});
