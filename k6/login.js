// CP-013 · D1: inicio de sesión bajo carga
// 20 usuarios virtuales durante 1 minuto contra POST /api/usuarios/login/
// Aprueba si el p95 es menor a 800 ms y fallan menos del 1 % de las peticiones.
//
// Correr (PowerShell, desde PractiVoz_Backend, con el backend encendido y TEST=true):
//   k6 run -e EMAIL=laura.gomez@uniempresarial.edu.co -e PASSWORD=<contraseña> k6/login.js
import http from 'k6/http';
import { check } from 'k6';
import exec from 'k6/execution';

const BASE_URL = __ENV.BASE_URL || 'http://127.0.0.1:8000';

export const options = {
  vus: 20,
  duration: '1m',
  thresholds: {
    http_req_duration: ['p(95)<800'],
    http_req_failed: ['rate<0.01'],
  },
};

// Antes de la carga: un login de prueba. Si el backend no está encendido o la cuenta no existe,
// se detiene aquí con un mensaje claro en lugar de llenar el reporte de errores de conexión.
export function setup() {
  const res = http.post(
    `${BASE_URL}/api/usuarios/login/`,
    JSON.stringify({ email: __ENV.EMAIL, password: __ENV.PASSWORD }),
    { headers: { 'Content-Type': 'application/json' } },
  );
  if (res.status !== 200) {
    exec.test.abort(
      res.status === 0
        ? `No hay backend en ${BASE_URL}: enciéndelo con "python manage.py runserver" y vuelve a correr k6`
        : `El login de prueba respondió ${res.status}: revisa EMAIL y PASSWORD o carga la semilla`,
    );
  }
}

export default function () {
  const res = http.post(
    `${BASE_URL}/api/usuarios/login/`,
    JSON.stringify({ email: __ENV.EMAIL, password: __ENV.PASSWORD }),
    { headers: { 'Content-Type': 'application/json' } },
  );

  check(res, {
    'responde 200': (r) => r.status === 200,
    // Si el servidor no respondió no hay cuerpo: se cuenta como fallo sin romper el script
    'trae el token de acceso': (r) => r.status === 200 && !!r.body && !!r.json('access'),
  });
}
