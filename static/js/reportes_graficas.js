// static/js/reportes_graficas.js
// Funciones para inicializar y manejar las gráficas de reportes

/**
 * Inicializa la gráfica de consumo diario
 * @param {Object} datos - Datos para la gráfica
 */
function inicializarGraficaConsumoDiario(datos) {
    const canvas = document.getElementById('graficaConsumoDiario');
    if (!canvas) {
        console.error('No se encontró el canvas para gráfica de consumo diario');
        return;
    }

    if (!datos || !datos.labels || datos.labels.length === 0) {
        canvas.innerHTML = crearMensajeSinDatos('No hay datos de consumo diario');
        return;
    }

    try {
        const ctx = canvas.getContext('2d');
        new Chart(ctx, {
            type: 'bar',
            data: {
                labels: datos.labels,
                datasets: datos.datasets || [{
                    label: 'Consumo Diario (Pesos)',
                    data: datos.data || [],
                    backgroundColor: '#007bff',
                    borderColor: '#0056b3',
                    borderWidth: 2
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    title: {
                        display: true,
                        text: 'Consumo de Combustible por Día',
                        font: {
                            size: 16
                        }
                    },
                    legend: {
                        display: true,
                        position: 'top'
                    },
                    tooltip: {
                        callbacks: {
                            label: function(context) {
                                return `Consumo: ${context.parsed.y} pesos`;
                            }
                        }
                    }
                },
                scales: {
                    y: {
                        beginAtZero: true,
                        title: {
                            display: true,
                            text: 'pesos'
                        },
                        ticks: {
                            callback: function(value) {
                                return value + ' P';
                            }
                        }
                    },
                    x: {
                        title: {
                            display: true,
                            text: 'Fecha'
                        }
                    }
                },
                animation: {
                    duration: 1000,
                    easing: 'easeInOutQuart'
                }
            }
        });
    } catch (error) {
        console.error('Error al crear gráfica de consumo diario:', error);
        canvas.innerHTML = crearMensajeError('Error al cargar la gráfica');
    }
}

/**
 * Inicializa la gráfica de consumo por vehículo
 * @param {Object} datos - Datos para la gráfica
 */
function inicializarGraficaConsumoVehiculo(datos) {
    const canvas = document.getElementById('graficaConsumoVehiculo');
    if (!canvas) {
        console.error('No se encontró el canvas para gráfica de consumo por vehículo');
        return;
    }

    if (!datos || !datos.labels || datos.labels.length === 0) {
        canvas.innerHTML = crearMensajeSinDatos('No hay datos de consumo por vehículo');
        return;
    }

    try {
        const ctx = canvas.getContext('2d');
        new Chart(ctx, {
            type: 'bar',
            data: {
                labels: datos.labels,
                datasets: [{
                    label: 'Consumo por Vehículo (Pesos)',
                    data: datos.data,
                    backgroundColor: '#28a745',
                    borderColor: '#1e7e34',
                    borderWidth: 1
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                indexAxis: 'y', // Barras horizontales
                plugins: {
                    title: {
                        display: true,
                        text: 'Consumo por Vehículo (Top 10)',
                        font: {
                            size: 16
                        }
                    },
                    legend: {
                        display: false
                    },
                    tooltip: {
                        callbacks: {
                            label: function(context) {
                                return `Consumo: ${context.parsed.x} Pesos`;
                            }
                        }
                    }
                },
                scales: {
                    x: {
                        beginAtZero: true,
                        title: {
                            display: true,
                            text: 'Pesos'
                        },
                        ticks: {
                            callback: function(value) {
                                return value + ' P';
                            }
                        }
                    }
                },
                animation: {
                    duration: 1000,
                    easing: 'easeInOutQuart'
                }
            }
        });
    } catch (error) {
        console.error('Error al crear gráfica de consumo por vehículo:', error);
        canvas.innerHTML = crearMensajeError('Error al cargar la gráfica');
    }
}

/**
 * Inicializa la gráfica de distribución por tarjeta
 * @param {Object} datos - Datos para la gráfica
 */
function inicializarGraficaDistribucionTarjeta(datos) {
    const canvas = document.getElementById('graficaDistribucionTarjeta');
    if (!canvas) {
        console.error('No se encontró el canvas para gráfica de distribución por tarjeta');
        return;
    }

    if (!datos || !datos.labels || datos.labels.length === 0) {
        canvas.innerHTML = crearMensajeSinDatos('No hay datos de distribución por tarjeta');
        return;
    }

    try {
        const ctx = canvas.getContext('2d');
        new Chart(ctx, {
            type: 'pie',
            data: {
                labels: datos.labels,
                datasets: [{
                    data: datos.data,
                    backgroundColor: [
                        '#007bff', '#28a745', '#dc3545', '#ffc107', '#6f42c1',
                        '#e83e8c', '#fd7e14', '#20c997', '#6610f2', '#6c757d',
                        '#17a2b8', '#ff6b6b', '#4ecdc4', '#45b7d1', '#96ceb4',
                        '#feca57', '#ff9ff3', '#54a0ff', '#5f27cd', '#00d2d3'
                    ],
                    borderWidth: 1,
                    borderColor: '#fff'
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    title: {
                        display: true,
                        text: 'Distribución por Tarjeta de Gasolina',
                        font: {
                            size: 16
                        }
                    },
                    legend: {
                        position: 'right',
                        labels: {
                            boxWidth: 12,
                            font: {
                                size: 11
                            }
                        }
                    },
                    tooltip: {
                        callbacks: {
                            label: function(context) {
                                const label = context.label || '';
                                const value = context.parsed || 0;
                                const total = context.dataset.data.reduce((a, b) => a + b, 0);
                                const percentage = Math.round((value / total) * 100);
                                return `${label}: ${value} L (${percentage}%)`;
                            }
                        }
                    }
                },
                animation: {
                    duration: 1000,
                    easing: 'easeInOutQuart'
                }
            }
        });
    } catch (error) {
        console.error('Error al crear gráfica de distribución por tarjeta:', error);
        canvas.innerHTML = crearMensajeError('Error al cargar la gráfica');
    }
}

/**
 * Inicializa la gráfica de tendencia semanal
 * @param {Object} datos - Datos para la gráfica
 */
function inicializarGraficaTendenciaSemanal(datos) {
    const canvas = document.getElementById('graficaTendenciaSemanal');
    if (!canvas) {
        console.error('No se encontró el canvas para gráfica de tendencia semanal');
        return;
    }

    if (!datos || !datos.labels || datos.labels.length === 0) {
        canvas.innerHTML = crearMensajeSinDatos('No hay datos de tendencia semanal');
        return;
    }

    try {
        const ctx = canvas.getContext('2d');
        new Chart(ctx, {
            type: 'line',
            data: {
                labels: datos.labels,
                datasets: [{
                    label: 'Tendencia Semanal (Pesos)',
                    data: datos.data,
                    backgroundColor: 'rgba(255, 193, 7, 0.2)',
                    borderColor: '#ffc107',
                    borderWidth: 3,
                    fill: true,
                    tension: 0.4,
                    pointBackgroundColor: '#ffc107',
                    pointBorderColor: '#fff',
                    pointBorderWidth: 2,
                    pointRadius: 5,
                    pointHoverRadius: 7
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    title: {
                        display: true,
                        text: 'Tendencia de Consumo Semanal',
                        font: {
                            size: 16
                        }
                    },
                    legend: {
                        display: true,
                        position: 'top'
                    },
                    tooltip: {
                        callbacks: {
                            label: function(context) {
                                return `Consumo: ${context.parsed.y} pesos`;
                            }
                        }
                    }
                },
                scales: {
                    y: {
                        beginAtZero: true,
                        title: {
                            display: true,
                            text: 'Pesos'
                        },
                        ticks: {
                            callback: function(value) {
                                return value + ' P';
                            }
                        }
                    },
                    x: {
                        title: {
                            display: true,
                            text: 'Semanas'
                        }
                    }
                },
                animation: {
                    duration: 1000,
                    easing: 'easeInOutQuart'
                }
            }
        });
    } catch (error) {
        console.error('Error al crear gráfica de tendencia semanal:', error);
        canvas.innerHTML = crearMensajeError('Error al cargar la gráfica');
    }
}

/**
 * Crea un mensaje HTML para cuando no hay datos
 * @param {string} mensaje - Mensaje a mostrar
 * @returns {string} HTML del mensaje
 */
function crearMensajeSinDatos(mensaje) {
    return `
        <div class="text-center p-4">
            <i class="fas fa-chart-bar fa-3x text-muted mb-3"></i>
            <p class="text-muted mb-0">${mensaje}</p>
        </div>
    `;
}

/**
 * Crea un mensaje HTML para cuando hay error
 * @param {string} mensaje - Mensaje a mostrar
 * @returns {string} HTML del mensaje
 */
function crearMensajeError(mensaje) {
    return `
        <div class="text-center p-4">
            <i class="fas fa-exclamation-triangle fa-3x text-danger mb-3"></i>
            <p class="text-danger mb-0">${mensaje}</p>
        </div>
    `;
}

/**
 * Función principal para inicializar todas las gráficas
 * @param {Object} datosGraficas - Objeto con todos los datos de gráficas
 */
function inicializarTodasLasGraficas(datosGraficas) {
    console.log('Inicializando todas las gráficas...', datosGraficas);
    
    inicializarGraficaConsumoDiario(datosGraficas.consumo_diario);
    inicializarGraficaConsumoVehiculo(datosGraficas.consumo_vehiculo);
    inicializarGraficaDistribucionTarjeta(datosGraficas.distribucion_tarjeta);
    inicializarGraficaTendenciaSemanal(datosGraficas.tendencia_semanal);
}

/**
 * Función para recargar gráficas con nuevos datos (para futuras implementaciones AJAX)
 * @param {Object} nuevosDatos - Nuevos datos para las gráficas
 */
function recargarGraficas(nuevosDatos) {
    console.log('Recargando gráficas con nuevos datos...', nuevosDatos);
    
    // Destruir gráficas existentes
    destruirGraficas();
    
    // Inicializar con nuevos datos
    inicializarTodasLasGraficas(nuevosDatos);
}

/**
 * Destruye todas las gráficas existentes
 */
function destruirGraficas() {
    const charts = Chart.instances;
    Object.keys(charts).forEach(key => {
        charts[key].destroy();
    });
}

/**
 * Muestra estado de carga en las gráficas
 */
function mostrarCargandoGraficas() {
    const canvases = document.querySelectorAll('canvas');
    canvases.forEach(canvas => {
        canvas.innerHTML = `
            <div class="text-center p-3">
                <i class="fas fa-spinner fa-spin fa-2x text-primary"></i>
                <p class="mt-2 text-muted">Cargando datos...</p>
            </div>
        `;
    });
}

// Exportar funciones para uso global
window.inicializarGraficaConsumoDiario = inicializarGraficaConsumoDiario;
window.inicializarGraficaConsumoVehiculo = inicializarGraficaConsumoVehiculo;
window.inicializarGraficaDistribucionTarjeta = inicializarGraficaDistribucionTarjeta;
window.inicializarGraficaTendenciaSemanal = inicializarGraficaTendenciaSemanal;
window.inicializarTodasLasGraficas = inicializarTodasLasGraficas;
window.recargarGraficas = recargarGraficas;
window.destruirGraficas = destruirGraficas;
window.mostrarCargandoGraficas = mostrarCargandoGraficas;

console.log('reportes_graficas.js cargado correctamente');