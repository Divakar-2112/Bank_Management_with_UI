document.addEventListener("DOMContentLoaded", () => {
    const alerts = document.querySelectorAll('.alert');
    const hamburger = document.getElementById('hamburger');
    const sidebar = document.getElementById('sideMenu');
    const closebtn = document.getElementById('closeBtn');
   const spinner = document.getElementById('loadingSpinner');
   
    window.addEventListener('load', () => {
    setTimeout(() => spinner.classList.add('hidden'), 500);
    });

    if (closebtn && sidebar) {
        closebtn.addEventListener('click', () => {
            sidebar.classList.remove('active');
        });
    }

    alerts.forEach(alert => {
        setTimeout(() => {
            alert.classList.add('fade-out');
            setTimeout(() => alert.remove(), 500); // Remove from DOM after fade-out
        }, 3000);
    });

    // Toggle sidebar visibility on hamburger click
    if (hamburger && sidebar) {
        hamburger.addEventListener('click', () => {
            sidebar.classList.toggle('active');
        });
    }

    // Close sidebar on overlay click
    const overlay = document.getElementById('overlay');
    if (overlay) {
        overlay.addEventListener('click', () => {
            sidebar.classList.remove('active');
        });
    }

});

