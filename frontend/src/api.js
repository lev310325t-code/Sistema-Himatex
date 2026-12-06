import { previewRequest } from "./preview";

export async function api(path, options = {}) {
  if (window.TEXTIL_PREVIEW) return previewRequest(path, options);
  const token = sessionStorage.getItem("textil-token");
  const response = await fetch(`/api${path}`, {
    ...options,
    headers: {
      "Content-Type": "application/json",
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
      ...options.headers,
    },
  });
  if (!response.ok) {
    let message = "No se pudo completar la operación.";
    try {
      const error = await response.json();
      message =
        typeof error.detail === "string"
          ? error.detail
          : error.detail?.map((x) => x.msg).join("; ") || message;
    } catch {
      /* Puede tratarse de una respuesta del proxy. */
    }
    if (response.status === 401 && path !== "/auth/login") {
      sessionStorage.removeItem("textil-token");
      window.dispatchEvent(new Event("textil-session-expired"));
    }
    throw new Error(message);
  }
  return response.json();
}

export const send = (path, payload, method = "POST") =>
  api(path, { method, body: JSON.stringify(payload) });

export async function exportSales() {
  const response = await fetch("/api/sales/export", {
    headers: {
      Authorization: `Bearer ${sessionStorage.getItem("textil-token")}`,
    },
  });
  if (!response.ok)
    throw new Error("No se pudo exportar. Comprueba tu sesión.");
  const url = URL.createObjectURL(await response.blob());
  const link = document.createElement("a");
  link.href = url;
  link.download = "ventas.csv";
  link.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

export async function download(path, filename) {
  if (window.TEXTIL_PREVIEW)
    throw new Error("No hay documentos guardados en esta vista previa.");
  const response = await fetch(`/api${path}`, {
    headers: {
      Authorization: `Bearer ${sessionStorage.getItem("textil-token")}`,
    },
  });
  if (!response.ok)
    throw new Error("No se pudo descargar el documento. Comprueba tu acceso.");
  const url = URL.createObjectURL(await response.blob());
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  a.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}
