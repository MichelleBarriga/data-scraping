document.getElementById('formulario').addEventListener('submit', function(event) {
    event.preventDefault();
    const form = event.target;
    const formData = new FormData(form);

    document.getElementById('progressContainer').style.display = 'block';

    const start_date = formData.get('start_date');
    const end_date = formData.get('end_date');
    const newspaper = formData.get('newspaper');

    const url = `/scrape?start_date=${start_date}&end_date=${end_date}&newspaper=${newspaper}`;

    const eventSource = new EventSource(url);

    eventSource.onmessage = function(event) {
        const progressBar = document.getElementById('progressBar');
        const progress = parseInt(event.data);
        progressBar.style.width = `${progress}%`;
        progressBar.textContent = `${progress}%`;
        if (progress == 100) {
            eventSource.close();
            document.getElementById('status').textContent = "Los datos se han extraído correctamente.";
        }
    };

    eventSource.onerror = function() {
        eventSource.close();
        document.getElementById('status').textContent = "Error al extraer los datos.";
    };
});

document.getElementById('extraerBtn').addEventListener('click', function() {
    document.getElementById('progressContainer').style.display = 'none';
    document.getElementById('status').textContent = '';
    document.getElementById('progressBar').style.width = '0%';
    document.getElementById('progressBar').textContent = '0%';
});

var today = new Date();
var dd = String(today.getDate()).padStart(2, '0');
var mm = String(today.getMonth() + 1).padStart(2, '0'); 
var yyyy = today.getFullYear();
today = yyyy + '-' + mm + '-' + dd;
document.getElementById("start_date").max = today;
document.getElementById("end_date").max = today;