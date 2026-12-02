
document.addEventListener("DOMContentLoaded", function () {
    const slides = document.querySelectorAll('.bg-slide');
    if (slides.length === 0) return;

    let currentSlide = 0;

    function nextBackgroundSlide() {
        slides[currentSlide].classList.remove('active');
        currentSlide = (currentSlide + 1) % slides.length;
        slides[currentSlide].classList.add('active');
    }

    // Executa a troca de imagem a cada 3 segundos
    setInterval(nextBackgroundSlide, 3000);
});