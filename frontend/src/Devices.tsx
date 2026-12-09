import { useEffect, useState } from "react";
import { api, PushConfig } from "./api";

/** Detecta la plataforma para dar la instrucción correcta a cada persona. */
function platform() {
  const ua = navigator.userAgent;
  const ios = /iPad|iPhone|iPod/.test(ua) || (ua.includes("Macintosh") && navigator.maxTouchPoints > 1);
  const android = /Android/.test(ua);
  const standalone =
    window.matchMedia("(display-mode: standalone)").matches || (navigator as Navigator & { standalone?: boolean }).standalone === true;
  const pushSupported = "serviceWorker" in navigator && "PushManager" in window && "Notification" in window;
  return { ios, android, standalone, pushSupported };
}

function b64ToBytes(base64url: string): Uint8Array {
  const pad = "=".repeat((4 - (base64url.length % 4)) % 4);
  const raw = atob((base64url + pad).replace(/-/g, "+").replace(/_/g, "/"));
  return Uint8Array.from(raw, (c) => c.charCodeAt(0));
}

type State = "unknown" | "on" | "off" | "denied" | "busy";

export default function Devices() {
  const [config, setConfig] = useState<PushConfig | null>(null);
  const [state, setState] = useState<State>("unknown");
  const [message, setMessage] = useState("");
  const p = platform();

  useEffect(() => {
    api.pushConfig().then(setConfig).catch(() => setConfig(null));
    if (!p.pushSupported) return setState("off");
    if (Notification.permission === "denied") return setState("denied");
    navigator.serviceWorker.getRegistration().then(async (reg) => {
      const sub = await reg?.pushManager.getSubscription();
      setState(sub ? "on" : "off");
    });
  }, []);

  const enable = async () => {
    if (!config?.vapid_public_key) return;
    setState("busy");
    setMessage("");
    try {
      const reg = await navigator.serviceWorker.register("/sw.js");
      await navigator.serviceWorker.ready;
      const permission = await Notification.requestPermission();
      if (permission !== "granted") {
        setState(permission === "denied" ? "denied" : "off");
        return;
      }
      const sub = await reg.pushManager.subscribe({
        userVisibleOnly: true,
        applicationServerKey: b64ToBytes(config.vapid_public_key),
      });
      await api.pushSubscribe(sub.toJSON());
      setState("on");
      const { sent } = await api.pushTest();
      setMessage(sent > 0 ? "Listo: te mandé una notificación de prueba." : "Activado.");
    } catch (e) {
      setState("off");
      setMessage((e as Error).message);
    }
  };

  const disable = async () => {
    setState("busy");
    const reg = await navigator.serviceWorker.getRegistration();
    const sub = await reg?.pushManager.getSubscription();
    if (sub) {
      await api.pushUnsubscribe(sub.endpoint).catch(() => {});
      await sub.unsubscribe();
    }
    setState("off");
    setMessage("");
  };

  const pushReady = Boolean(config?.vapid_public_key);
  const needsInstall = p.ios && !p.standalone;

  return (
    <section className="card">
      <div className="devices">
        <div>
          <h2>Alertas en tus dispositivos</h2>
          <div className="channels">
            <span className={`tag ${state === "on" ? "ok" : ""}`}>Push en este dispositivo: {state === "on" ? "activo" : "apagado"}</span>
            <span className={`tag ${config?.sms_alerts ? "ok" : ""}`}>
              SMS a tu teléfono: {config?.sms_alerts ? "activo" : "sin configurar"}
            </span>
          </div>
        </div>
        {pushReady && p.pushSupported && !needsInstall && state !== "denied" && (
          state === "on" ? (
            <button className="ghost" onClick={disable}>Desactivar aquí</button>
          ) : (
            <button type="submit" disabled={state === "busy"} onClick={enable}>
              {state === "busy" ? "Activando…" : "Activar alertas aquí"}
            </button>
          )
        )}
      </div>

      {needsInstall && (
        <div className="hint">
          <strong>En iPhone/iPad:</strong> toca <strong>Compartir</strong> → <strong>Agregar a pantalla de inicio</strong>, abre NullDial
          desde ese ícono y vuelve aquí para activar las alertas (requiere iOS 16.4 o más reciente).
        </div>
      )}
      {state === "denied" && (
        <div className="hint">Bloqueaste las notificaciones para este sitio. Actívalas en los ajustes del navegador y recarga.</div>
      )}
      {!pushReady && (
        <div className="hint">Push sin configurar en el servidor: genera llaves con <code>python scripts/gen_vapid.py</code> y ponlas en <code>.env</code>.</div>
      )}
      {config?.sms_alerts ? (
        <div className="hint">
          <strong>Cualquier teléfono, incluso sin internet:</strong> te llegará un SMS por cada intento nuevo. Responde{" "}
          <code>1 CÓDIGO</code> (permitir una vez), <code>2 CÓDIGO</code> (whitelist) o <code>3 CÓDIGO</code> (bloquear).
        </div>
      ) : (
        <div className="hint">
          Para recibir alertas por SMS en cualquier teléfono (iPhone, Android o básico), define <code>CONTROL_NUMBER</code> en <code>.env</code>.
        </div>
      )}
      {message && <p className="muted">{message}</p>}
    </section>
  );
}
