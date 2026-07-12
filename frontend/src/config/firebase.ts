import { initializeApp } from 'firebase/app';
import { getDatabase, ref, onValue, query, limitToLast, orderByKey, type DatabaseReference } from 'firebase/database';

const firebaseConfig = {
  apiKey:            import.meta.env.VITE_FIREBASE_API_KEY            || 'AIzaSyDnhqTSPFgRBDThWNr1DMleAzj0yCcDJ_g',
  authDomain:        import.meta.env.VITE_FIREBASE_AUTH_DOMAIN        || 'seagrow-c2522.firebaseapp.com',
  databaseURL:       import.meta.env.VITE_FIREBASE_DATABASE_URL       || 'https://seagrow-c2522-default-rtdb.asia-southeast1.firebasedatabase.app',
  projectId:         import.meta.env.VITE_FIREBASE_PROJECT_ID         || 'seagrow-c2522',
  storageBucket:     import.meta.env.VITE_FIREBASE_STORAGE_BUCKET     || 'seagrow-c2522.firebasestorage.app',
  messagingSenderId: import.meta.env.VITE_FIREBASE_MESSAGING_SENDER_ID || '85154399098',
  appId:             import.meta.env.VITE_FIREBASE_APP_ID             || '1:85154399098:web:88af1433ea58c7ac634cc3',
};

// Firebase paths — HARUS sama persis dengan backend/services/firebase_service.py.
// Kalau salah satu sisi diubah sendirian, dashboard membaca cabang kosong: tidak ada
// error, tidak ada peringatan, grafiknya cuma diam selamanya.
export const DEVICE_ID = 'SEAGROW-T001';

export const REALTIME_PATH = `devices/${DEVICE_ID}/sensorData/monitoring real time`;
export const HISTORY_PATH  = `devices/${DEVICE_ID}/sensorData/history`;
export const NET_CMD_PATH  = (deviceId = DEVICE_ID) => `devices/${deviceId}/command/net`;
export const STEPPER_PATH  = (deviceId = DEVICE_ID) => `devices/${deviceId}/stepper`;

const app      = initializeApp(firebaseConfig);
const database = getDatabase(app);

export function getSensorRealtimeRef(): DatabaseReference {
  return ref(database, REALTIME_PATH);
}

export function getSensorHistoryRef(limit = 30) {
  return query(ref(database, HISTORY_PATH), orderByKey(), limitToLast(limit));
}

export function getNetCommandRef(deviceId = DEVICE_ID): DatabaseReference {
  return ref(database, NET_CMD_PATH(deviceId));
}

/** Heartbeat ESP32 stepper — untuk tahu board-nya hidup atau tidak. */
export function getStepperRef(deviceId = DEVICE_ID): DatabaseReference {
  return ref(database, STEPPER_PATH(deviceId));
}

export { database, ref, onValue };
