document.addEventListener('DOMContentLoaded', () => {
    const socket = io.connect('http://' + document.domain + ':' + location.port);

    const statusElement = document.getElementById('stm32-status');
    const parameterInputs = document.querySelectorAll('#parameter-form input');

    // --- Socket.IO Event Handlers ---
    socket.on('connect', () => {
        console.log('Connected to server');
        statusElement.textContent = 'Connected to server. Waiting for STM32...';
        statusElement.style.color = '#333';
    });

    socket.on('disconnect', () => {
        console.log('Disconnected from server');
        statusElement.textContent = 'Disconnected from server';
        statusElement.style.color = '#d9534f';
    });

    socket.on('stm32_status', (data) => {
        console.log('Status update:', data);
        statusElement.textContent = data.message || 'No message';
        if (data.message && data.message.toLowerCase().includes("running")) {
            statusElement.style.color = '#5cb85c'; // Green
        } else {
            statusElement.style.color = '#f0ad4e'; // Orange
        }
    });

    socket.on('stm32_data', (data) => {
        console.log('Received data from STM32:', data);
        if (data.status) {
             statusElement.textContent = `STM32 Status: ${data.status}`;
             if (data.status.toLowerCase() === "running") {
                statusElement.style.color = '#5cb85c'; // Green
             } else {
                statusElement.style.color = '#f0ad4e'; // Orange
             }
        }
        if (data.parameters) {
            updateForm(data.parameters);
        }
    });

    // --- DOM Event Handlers ---
    parameterInputs.forEach(input => {
        input.addEventListener('change', (event) => {
            const parameter = event.target.dataset.param;
            const value = event.target.value;
            console.log(`Updating ${parameter} to ${value}`);
            socket.emit('update_parameter', { parameter, value });
        });
    });

    // --- Helper Functions ---
    function updateForm(parameters) {
        for (const param in parameters) {
            const input = document.querySelector(`input[data-param="${param}"]`);
            if (input) {
                input.value = parameters[param];
            }
        }
    }
});
