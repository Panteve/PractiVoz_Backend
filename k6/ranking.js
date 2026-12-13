// CP-067 · D2: ranking de empresas bajo carga
// Rampa de 0 a 50 usuarios virtuales en 30 s y 1 minuto sostenido contra GET /api/empresas/ranking/,
// con 200 empresas y 2.000 evaluaciones (python manage.py seed_volumen).
// Aprueba si el p95 del ranking es menor a 1.000 ms y fallan menos del 1 % de las peticiones.
//
// Correr (PowerShell, desde PractiVoz_Backend, con el backend encendido y TEST=true):
//   k6 run -e EMAIL=laura.gomez@uniempresarial.edu.co -e PASSWORD=<contraseña> k6/ranking.js
import http from 'k6/http';
import { check } from 'k6';
import exec from 'k6/execution';

const BASE_URL = __ENV.BASE_URL || 'http://127.0.0.1:8000';

export const options = {
  stages: [
    { duration: '30s', target: 50 }, // rampa de 0 a 50 usuarios
    { duration: '1m', target: 50 },  // 50 usuarios sostenidos
  ],
  thresholds: {
    // Solo las peticiones del ranking (el login del setup no cuenta)
    'http_req_duration{name:ranking}': ['p(95)<1000'],
    'http_req_failed{name:ranking}': ['rate<0.01'],
  },
};

// El ranking exige sesión: se inicia sesión una sola vez y todos los usuarios virtuales usan ese token
export function setup() {
  const res = http.post(
    `${BASE_URL}/api/usuarios/login/`,
    JSON.stringify({ email: __ENV.EMAIL, password: __ENV.PASSWORD }),
    { headers: { 'Content-Type': 'application/json' }, tags: { name: 'login' } },
  );
  if (res.status !== 200) {
    exec.test.abort(
      res.status === 0
        ? `No hay backend en ${BASE_URL}: enciéndelo con "python manage.py runserver" y vuelve a correr k6`
        : `El login respondió ${res.status}: revisa EMAIL y PASSWORD o carga la semilla`,
    );
  }
  return { token: res.json('access') };
}

export default function (datos) {
  const res = http.get(`${BASE_URL}/api/empresas/ranking/`, {
    headers: { Authorization: `Bearer ${datos.token}` },
    tags: { name: 'ranking' },
  });

  check(res, {
    'responde 200': (r) => r.status === 200,
    'trae el ranking': (r) => r.status === 200 && !!r.body && Array.isArray(r.json('ranking')),
  });
}
