document.addEventListener("DOMContentLoaded", function () {
    const track = document.querySelector('.carousel-track');
    if (!track) return;

    const slides = Array.from(track.children);
    const nextButton = document.querySelector('.carousel-button--right');
    const prevButton = document.querySelector('.carousel-button--left');

    const slideWidth = slides[0].getBoundingClientRect().width;

    // Organiza as imagens lado a lado
    slides.forEach((slide, index) => {
        slide.style.left = slideWidth * index + 'px';
    });

    const moveToSlide = (track, currentSlide, targetSlide) => {
        track.style.transform = 'translateX(-' + targetSlide.style.left + ')';
        currentSlide.classList.remove('current-slide');
        targetSlide.classList.add('current-slide');
    }

    const moveToNextSlide = () => {
        const currentSlide = track.querySelector('.current-slide');
        let nextSlide = currentSlide.nextElementSibling;
        if (!nextSlide) {
            nextSlide = slides[0]; // Volta para a primeira foto quando chegar ao fim
        }
        moveToSlide(track, currentSlide, nextSlide);
    };

    // Botão Próximo
    if (nextButton) {
        nextButton.addEventListener('click', e => {
            moveToNextSlide();
            resetTimer(); // Reinicia o tempo automático ao clicar
        });
    }

    // Botão Anterior
    if (prevButton) {
        prevButton.addEventListener('click', e => {
            const currentSlide = track.querySelector('.current-slide');
            let prevSlide = currentSlide.previousElementSibling;
            if (!prevSlide) {
                prevSlide = slides[slides.length - 1]; // Vai para a última foto
            }
            moveToSlide(track, currentSlide, prevSlide);
            resetTimer(); // Reinicia o tempo automático ao clicar
        });
    }

    // Passagem automática a cada 4 segundos
    let slideInterval = setInterval(moveToNextSlide, 4000);

    function resetTimer() {
        clearInterval(slideInterval);
        slideInterval = setInterval(moveToNextSlide, 4000);
    }
});