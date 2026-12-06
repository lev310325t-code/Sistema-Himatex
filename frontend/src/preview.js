// Read-only presentation adapter. It never authenticates, fetches, saves or trains.
export async function previewRequest(path, options = {}) {
  if ((options.method || "GET") !== "GET") {
    throw new Error(
      "Vista previa de solo lectura: esta acción se habilitará en la versión conectada. No se guardó información.",
    );
  }
  const role =
    sessionStorage.getItem("textil-preview-token") === "preview-supervisor"
      ? "supervisor"
      : "administrador";
  const permissions = [
    "catalogos",
    "fichas",
    "ordenes",
    "almacen",
    "ventas",
    "reportes",
    ...(role === "administrador" ? ["usuarios"] : []),
  ];
  if (path === "/auth/me")
    return { id: 0, username: "Vista previa", role, permissions };
  if (path === "/dashboard")
    return {
      monthly_sales: null,
      monthly_units: null,
      finished_units: null,
      active_orders: null,
      alerts: [],
      pending_recipes: 0,
    };
  if(path === "/roles") return {administrador:["catalogos","fichas","ordenes","almacen","ventas","usuarios","reportes"],supervisor:["catalogos","fichas","ordenes","almacen","ventas","reportes"]};
  if (path === "/users")
    return {
      users: [],
      roles: {
        administrador: [
          "Administrar cuentas",
          "Operaciones",
          "Planificación y reportes",
        ],
        supervisor: [
          "Supervisar producción",
          "Operaciones autorizadas",
          "Planificación y reportes",
        ],
      },
    };
  if (path.startsWith("/products/") && path.endsWith("/recipe"))
    return { confirmed: false, lines: [] };
  if (path.startsWith("/planning"))
    return { rows: [], method: "Sin datos ni modelo entrenado." };
  if (path.startsWith("/reports/"))
    throw new Error(
      "No hay movimientos cargados. La vista previa no genera reportes con datos ficticios.",
    );
  return [];
}
