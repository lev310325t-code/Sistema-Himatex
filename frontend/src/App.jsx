import { useEffect, useRef, useState } from "react";
import { api, send, download } from "./api";
const PREVIEW = Boolean(window.TEXTIL_PREVIEW);
const SESSION = PREVIEW ? "textil-preview-token" : "textil-token";
const routeGroups = [
 {name:"Vista general", icon:"dashboard", pages:[["Dashboard","Panel de control"]]},
 {name:"Administración", icon:"users", pages:[["Usuarios y permisos","Usuarios"],["Roles","Roles"],["Parámetros","Parámetros"]]},
 {name:"Registros", icon:"box", pages:[["Lana","Insumos"],["Productos","Productos"],["Proveedores","Proveedores"]]},
 {name:"Operaciones", icon:"layers", pages:[["Planificación","Planificación de producción"],["Fichas técnicas","Fichas técnicas"],["Producción","Órdenes de producción"]]},
 {name:"Almacenes de insumos", icon:"warehouse", pages:[["insumos-in","Ingresos"],["insumos-out","Salidas"],["insumos-report-in","Reportes gral. de ingreso"],["insumos-report-out","Reportes gral. de salida"]]},
 {name:"Almacenes de producto terminado", icon:"warehouse", pages:[["prendas-in","Ingresos"],["prendas-out","Salidas"],["prendas-report-in","Reportes gral. de ingreso"],["prendas-report-out","Reportes gral. de salida"]]},
 {name:"Ventas", icon:"cart", pages:[["Ventas","Ventas"],["Clientes","Clientes"]]},
 {name:"Reportes", icon:"chart", pages:[["stock-report","Inventarios"],["sales-report","Ventas"],["kardex-insumos","Kardex insumos"],["kardex-prendas","Kardex producto terminado"]]},
];
const pageName = name => routeGroups.flatMap(g=>g.pages).find(p=>p[0]===name)?.[1] || name;
const warehouseKinds = {
 "insumos-in":["inicial_lana","compra_lana","devolucion_lana"], "insumos-out":["salida_lana"],
 "prendas-in":["inicial_prendas","recepcion_produccion"], "prendas-out":["salida_prendas"],
};
function Icon({name="box"}) {
 const paths={dashboard:"M3 3h7v7H3z M14 3h7v7h-7z M3 14h7v7H3z M14 14h7v7h-7z",users:"M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2 M16 3a4 4 0 0 1 0 8 M22 21v-2a4 4 0 0 0-3-3.8 M13 7a4 4 0 1 1-8 0 4 4 0 0 1 8 0",box:"M12 3 3 8l9 5 9-5-9-5 M3 8v10l9 5 9-5V8 M12 13v10",layers:"m12 3-10 5 10 5 10-5-10-5 M2 12l10 5 10-5 M2 17l10 5 10-5",warehouse:"M3 21V8l9-5 9 5v13 M7 21V11h10v10 M7 15h10 M7 18h10",cart:"M3 3h2l3 12h10l3-9H6 M10 20h.01 M18 20h.01",chart:"M4 3v18h17 M8 16v-5 M13 16V7 M18 16V4"};
 return <svg width="19" height="19" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true"><path d={paths[name]||paths.box}/></svg>;
}
const today = () => {
  const d = new Date();
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
};
const money = (v) =>
  new Intl.NumberFormat("es-BO", { style: "currency", currency: "BOB" }).format(
    Number(v),
  );
const num = (v) =>
  Number(v).toLocaleString("es-BO", { maximumFractionDigits: 4 });
const titles = {
  inicial_lana: "Existencias iniciales de lana",
  compra_lana: "Ingreso de lana",
  salida_lana: "Entrega a producción",
  devolucion_lana: "Devolución de lana",
  recepcion_produccion: "Recepción de prendas",
  inicial_prendas: "Existencias iniciales de prendas",
  venta: "Venta",
  salida_prendas: "Salida de prendas · baja, donación u otro motivo",
};
const blankDoc = (kind) => ({
  request_key: crypto.randomUUID(),
  kind,
  date: today(),
  reference: "",
  notes: "",
  party_id: null,
  order_id: null,
  lines: [],
});
function Field({ label, children, ...p }) {
  return (
    <label className="field">
      <span>{label}</span>
      {children || <input required {...p} />}
    </label>
  );
}
function Select({ label, items, ...p }) {
  return (
    <Field label={label}>
      <select required {...p}>
        <option value="">Seleccionar…</option>
        {items.map((i) => (
          <option key={i.id} value={i.id}>
            {i.label || i.name}
          </option>
        ))}
      </select>
    </Field>
  );
}
const parameterTypes = [["categoria","Categorías"],["modelo","Modelos"],["color","Colores"],["unidad","Unidades de medida"],["fabricante","Fabricantes"],["motivo_salida","Motivos de salida"]];
const validHex = value => /^#[0-9a-f]{6}$/i.test(value || "");
function Swatch({ hex }) {
  return validHex(hex) ? <span className="color-swatch" style={{backgroundColor:hex}} title={hex} aria-label={`Referencia ${hex}`}/> : <span className="muted">Sin referencia</span>;
}
function HexField({ initial = "" }) {
  const text = useRef(null), picker = useRef(null);
  return <div className="hex-field">
    <Field label="Referencia visual HEX (opcional)"><input ref={text} name="color_hex" placeholder="#000000" pattern="#[0-9a-fA-F]{6}" defaultValue={initial} onInput={e=>{picker.current.value=validHex(e.target.value)?e.target.value:"#000000";}}/></Field>
    <div className="hex-tools"><label className="field"><span>Elegir tono</span><input ref={picker} type="color" defaultValue={validHex(initial)?initial:"#000000"} onInput={e=>{text.current.value=e.target.value.toUpperCase();}}/></label>
    <button type="button" onClick={()=>{text.current.value=picker.current.value.toUpperCase();}}>Usar tono</button><button type="button" onClick={()=>{text.current.value="";picker.current.value="#000000";}}>Quitar referencia</button></div>
    <small>El tono es orientativo. Usa «Usar tono» para guardar incluso el negro inicial.</small>
  </div>;
}
function ColorFields({ makers, item }) {
  return <>
    <Field label="Código del fabricante" name="color_code" maxLength={24} pattern={"[A-Za-z0-9_\\-]+"} defaultValue={item?.color_code || ""}/>
    <Field label="Nombre del color" name="color_name" maxLength={60} defaultValue={item?.color_name || ""}/>
    <Field label="Fabricante (si se conoce)"><select name="manufacturer_id" defaultValue={item?.manufacturer_id || ""}><option value="">Por confirmar</option>{makers.map(m=><option key={m.id} value={m.id}>{m.name}</option>)}</select></Field>
    <HexField initial={item?.color_hex || ""}/>
  </>;
}
function ManufacturerFields({ item }) {
  return <>
    <Field label="Peso de una bolsa (kg)" name="bag_weight_kg" type="number" min="0.0001" step="0.0001" max="9999999999.9999" defaultValue={item?.bag_weight_kg ?? ""} required={false}/>
    <Field label="Precio de referencia por bolsa (Bs)" name="bag_reference_price" type="number" min="0" step="0.01" max="9999999999.99" defaultValue={item?.bag_reference_price ?? ""} required={false}/>
    <p className="muted">Datos de referencia del fabricante. No modifican las existencias ni los costos de movimientos confirmados.</p>
  </>;
}
function manufacturerPayload(v, item) {
  return {kind:"fabricante", name:v.name, active:item?.active ?? true,
    bag_weight_kg:v.bag_weight_kg === "" ? null : v.bag_weight_kg,
    bag_reference_price:v.bag_reference_price === "" ? null : v.bag_reference_price};
}
function colorPayload(v, item) {
  return {kind:"color", name:item?.name || v.color_name, color_code:v.color_code, color_name:v.color_name, manufacturer_id:Number(v.manufacturer_id)||null, color_hex:v.color_hex||null, active:item?.active ?? true};
}
function colorLabel(x, catalogs) {
  return x.color_code ? `${x.color_code} - ${x.color_name}${x.manufacturer_id ? ' · '+(catalogs.find(m=>m.id===x.manufacturer_id)?.name || 'Fabricante') : ''}` : x.name;
}
function ColorSelect({ label, name, items, catalogs, initial }) {
  const [value,setValue]=useState(initial || "");
  const ref=useRef(null);
  useEffect(()=>{setValue(initial || "");},[initial]);
  useEffect(()=>{const form=ref.current?.form; const reset=()=>setValue(initial || ""); form?.addEventListener("reset",reset);return ()=>form?.removeEventListener("reset",reset);},[initial]);
  const selected=items.find(x=>x.name===value);
  return <div className="color-select"><Field label={label}><select ref={ref} name={name} required value={value} onChange={e=>setValue(e.target.value)}><option value="">Seleccionar…</option>{items.map(x=><option key={x.id} value={x.name}>{colorLabel(x,catalogs)}</option>)}</select></Field>{selected && <div className="color-reference"><Swatch hex={selected.color_hex}/><span>{colorLabel(selected,catalogs)}</span></div>}</div>;
}
function Grid({ heads, rows }) {
  return (
    <div className="table-wrap">
      <table>
        <thead>
          <tr>
            {heads.map((x) => (
              <th key={x}>{x}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((r, i) => (
            <tr key={i}>
              {r.map((x, j) => (
                <td key={j}>{x}</td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
      {!rows.length && <p className="empty">Todavía no hay registros.</p>}
    </div>
  );
}
function Form({ title, children, onSubmit, button = "Guardar" }) {
  const [busy, setBusy] = useState(false);
  return (
    <form
      className="card"
      onSubmit={async (e) => {
        e.preventDefault();
        const form = e.currentTarget;
        setBusy(true);
        try {
          await onSubmit(Object.fromEntries(new FormData(form)));
          form.reset();
        } catch {
          /* Error shown by parent. */
        } finally {
          setBusy(false);
        }
      }}
    >
      <h3>{title}</h3>
      <div className="form-grid">{children}</div>
      <button disabled={busy} className="primary">
        {busy ? "Guardando…" : button}
      </button>
    </form>
  );
}
export default function App() {
  const [token, setToken] = useState(sessionStorage.getItem(SESSION));
  const [me, setMe] = useState(null);
  const [route, setRoute] = useState("Dashboard");
  const page = warehouseKinds[route] ? "Inventario" : route.startsWith("kardex-") ? "Reportes" : route;
  const [menuOpen,setMenuOpen]=useState(false);
  const [navSearch,setNavSearch]=useState("");
  const [roleList,setRoleList]=useState({});
  const [range,setRange]=useState({start:"",end:""});
  const [movementReport,setMovementReport]=useState(null);
  function setPage(next){setRoute(next);setMenuOpen(false);setMessage(null);setFilter("");setMovementReport(null);
    if(warehouseKinds[next])startDoc(warehouseKinds[next][0]);
    if(next==='Ventas')startDoc('venta');
    if(next.startsWith('kardex-')){setReportChoice({kind:next==='kardex-insumos'?'material':'producto',item_id:''});setReport(null);setValued(null);}
  }
  const [showPassword, setShowPassword] = useState(false);
  const [forecastTab, setForecastTab] = useState("Predicción");
  const [message, setMessage] = useState(null);
  const [data, setData] = useState({
    products: [],
    materials: [],
    catalogs: [],
    production: [],
    documents: [],
    sales: [],
    dashboard: {},
  });
  const [busy, setBusy] = useState(false);
  const [modal, setModal] = useState(null);
  const [parameterKind, setParameterKind] = useState("categoria");
  const [colorSearch, setColorSearch] = useState("");
  const [doc, setDoc] = useState(blankDoc("compra_lana"));
  const [docId, setDocId] = useState(null);
  const [line, setLine] = useState({
    item_id: "",
    quantity: "",
    price: "0",
    unit: "kg",
  });
  const [recipeId, setRecipeId] = useState("");
  const [lines, setLines] = useState([]);
  const [confirmed, setConfirmed] = useState(false);
  const [report, setReport] = useState(null);
  const [reportChoice, setReportChoice] = useState({
    kind: "material",
    item_id: "",
  });
  const [plan, setPlan] = useState(null);
  const [users, setUsers] = useState(null);
  const [audit, setAudit] = useState([]);
  const [consumption, setConsumption] = useState(null);
  const [filter, setFilter] = useState("");
  const [valued, setValued] = useState(null);
  const [defaults, setDefaults] = useState({});
  const fail = (e) => setMessage({ type: "error", text: e.message });
  const load = async () => {
    const owner = sessionStorage.getItem(SESSION);
    const names = [
      "products",
      "materials",
      "catalogs",
      "production",
      "documents",
      "sales",
      "dashboard",
    ];
    const values = await Promise.all(names.map((n) => api("/" + n)));
    if (owner === sessionStorage.getItem(SESSION))
      setData(Object.fromEntries(names.map((n, i) => [n, values[i]])));
  };
  const run = async (fn) => {
    setBusy(true);
    try {
      const result = await fn();
      await load();
      setMessage({
        type: "success",
        text: "Operación realizada correctamente.",
      });
      return result;
    } catch (e) {
      fail(e);
      throw e;
    } finally {
      setBusy(false);
    }
  };
  const resetSession = () => {
    sessionStorage.removeItem(SESSION);
    setToken(null);
    setMe(null);
    setPage("Dashboard");
    setUsers(null);
    setAudit([]);
    setConsumption(null);
    setReport(null);
    setValued(null);
    setPlan(null);
    setRecipeId("");
    setLines([]);
    setConfirmed(false);
    setModal(null);
    setMessage(null);
    setDefaults({});
    setDoc(blankDoc("compra_lana"));
    setDocId(null);
    setData({
      products: [],
      materials: [],
      catalogs: [],
      production: [],
      documents: [],
      sales: [],
      dashboard: {},
    });
  };
  useEffect(() => {
    let active = true;
    if (token)
      Promise.all([api("/auth/me"), load()])
        .then(([u]) => {
          if (active) setMe(u);
        })
        .catch((e) => {
          if (active) fail(e);
        });
    return () => {
      active = false;
    };
  }, [token]);
  useEffect(() => {
    window.addEventListener("textil-session-expired", resetSession);
    return () =>
      window.removeEventListener("textil-session-expired", resetSession);
  }, []);
  useEffect(() => {
    if (!recipeId) {
      setLines([]);
      setConfirmed(false);
      return;
    }
    let active = true;
    api(`/products/${recipeId}/recipe`)
      .then((r) => {
        if (active) {
          setLines(r.lines);
          setConfirmed(r.confirmed);
        }
      })
      .catch(fail);
    return () => {
      active = false;
    };
  }, [recipeId]);
  useEffect(() => {
    if (page === "Usuarios y permisos")
      api("/users").then(setUsers).catch(fail);
    if (
      page === "Reportes" &&
      ["administrador", "supervisor"].includes(me?.role)
    )
      api("/audit").then(setAudit).catch(fail);
  }, [page, me]);
  const catalog = (kind) =>
    data.catalogs.filter((x) => x.kind === kind && x.active);
  const productItems = data.products.map((x) => ({
    id: x.id,
    label: `${x.sku} · ${x.name} · ${x.color}${x.size ? " · " + x.size : ""}`,
  }));
  const materialColor = (material) => data.catalogs.find(c => c.kind === "color" && c.name === material?.color);
  const materialMaker = (material) => {
    const color = materialColor(material);
    return color?.manufacturer_id == null ? undefined : data.catalogs.find(c => c.kind === "fabricante" && c.id === color.manufacturer_id);
  };
  const materialItems = data.materials.map((x) => ({
    id: x.id,
    label: `${x.code} · ${x.name} · ${materialColor(x) ? colorLabel(materialColor(x), data.catalogs) : x.color} (${x.unit})`,
  }));
  const woolDoc = ["inicial_lana", "compra_lana", "salida_lana", "devolucion_lana"].includes(doc.kind);
  const selectedMaterial = woolDoc ? data.materials.find(x => x.id === Number(line.item_id)) : undefined;
  const selectedMaker = materialMaker(selectedMaterial);
  const canBuyBag = doc.kind === "compra_lana" && Boolean(selectedMaker?.active && Number(selectedMaker.bag_weight_kg) > 0);
  const bagMode = doc.kind === "compra_lana" && line.unit === "bolsa";
  const blankLine = kind => ({item_id: "", quantity: "", price: "0", unit: ["inicial_lana", "compra_lana", "salida_lana", "devolucion_lana"].includes(kind) ? "kg" : "unidad"});
  function changeLineItem(value) {
    if (doc.kind !== "compra_lana") return setLine({...line, item_id: value});
    const maker = materialMaker(data.materials.find(x => x.id === Number(value)));
    const keepBag = line.unit === "bolsa" && maker?.active && Number(maker.bag_weight_kg) > 0;
    setLine({...line, item_id: value, unit: keepBag ? "bolsa" : "kg", quantity: "", price: keepBag ? String(maker.bag_reference_price ?? "0") : "0"});
  }
  function changeLineUnit(unit) {
    if (doc.kind !== "compra_lana") return setLine({...line, unit});
    if (unit === "bolsa" && !canBuyBag) return;
    setLine({...line, unit, quantity: "", price: unit === "bolsa" ? String(selectedMaker.bag_reference_price ?? "0") : "0"});
  }
  const pName = (id) =>
    productItems.find((x) => x.id === Number(id))?.label || id;
  const mName = (id) =>
    materialItems.find((x) => x.id === Number(id))?.label || id;
  const can = (key) => me?.permissions.includes(key);
  const admin = ["administrador", "supervisor"].includes(me?.role);
  const nav=routeGroups.flatMap(g=>g.pages.map(p=>p[0])).filter(p=>!(["Usuarios y permisos","Roles"].includes(p)&&!can("usuarios")));
  const reportURL = () => `/reports/movements?warehouse=${route.startsWith('insumos')?'insumos':'terminados'}&direction=${route.endsWith('-in')?'ingreso':'salida'}${range.start?'&start='+range.start:''}${range.end?'&end='+range.end:''}`;
  useEffect(()=>{if(route==='Roles')api('/roles').then(setRoleList).catch(fail);},[route]);
  function startDoc(kind) {
    setDoc(blankDoc(kind));
    setDocId(null);
    setLine({
      item_id: "",
      quantity: "",
      price: "0",
      unit: [
        "inicial_lana",
        "compra_lana",
        "salida_lana",
        "devolucion_lana",
      ].includes(kind)
        ? "kg"
        : "unidad",
    });
  }
  function chooseOrder(value) {
    const id = Number(value) || null;
    const order = data.production.find((x) => x.id === id);
    let next = [];
    if (order) {
      if (doc.kind === "salida_lana")
        next = order.recipe_snapshot.map((x) => ({
          item_id: x.material_id,
          quantity: x.quantity,
          price: "0",
          unit: "kg",
        }));
      if (doc.kind === "recepcion_produccion")
        next = [
          {
            item_id: order.product_id,
            quantity: String(order.quantity - order.received),
            price: "0",
            unit: "unidad",
          },
        ];
    }
    setDoc({ ...doc, order_id: id, lines: next });
  }
  function CatalogSelect({ kind, label, name }) {
    return (
      <div className="select-add">
        {kind === "color" ? <ColorSelect label={label} name={name} items={catalog(kind)} catalogs={data.catalogs} initial={defaults[kind] || ""}/> : <Select
          label={label}
          name={name}
          defaultValue={defaults[kind] || ""}
          items={catalog(kind).map((x) => ({ id: x.name, name: kind === "color" ? colorLabel(x,data.catalogs) : x.name }))}
        />}
        {admin && (
          <button
            type="button"
            title={`Añadir ${label}`}
            onClick={() => setModal(kind)}
          >
            +
          </button>
        )}
      </div>
    );
  }
  if (!token)
    return (
      <main className="login">
        <section className="login-story">
          <span className="eyebrow">HIMATEX / GESTIÓN TEXTIL</span>
          <h1>
            Del hilo
            <br />a la próxima
            <br />
            colección.
          </h1>
          <p>Conecta la lana, la producción y las ventas en un mismo lugar.</p>
          <div className="weave">▦</div>
          <small>Sistema-Himatex · Gestión textil integrada</small>
        </section>
        <section className="login-form">
          <Form
            title="Iniciar sesión"
            button="Ingresar"
            onSubmit={async (v) => {
              try {
                const r = await send("/auth/login", {
                  username: v.username.toLowerCase(),
                  password: v.password,
                });
                sessionStorage.setItem(SESSION, r.access_token);
                setToken(r.access_token);
                setMessage(null);
              } catch (e) {
                fail(e);
                throw e;
              }
            }}
          >
            <Field
              label="Correo Gmail"
              name="username"
              pattern={String.raw`[A-Za-z0-9._%+\-]+@gmail\.com`}
              title="Introduce el Gmail autorizado"
              type="email"
              autoComplete="username"
            />
            <Field
              label="Contraseña"
              name="password"
              type={showPassword ? "text" : "password"}
              minLength={8}
              maxLength={12}
              autoComplete="current-password"
            />
            <label className="check">
              <input
                type="checkbox"
                checked={showPassword}
                onChange={(e) => setShowPassword(e.target.checked)}
              />
              Mostrar contraseña
            </label>
            <p className="muted">
              8 a 12 caracteres: mayúscula, minúscula, número y símbolo.
              Contraseña propia del sistema.
            </p>
          </Form>
          {PREVIEW && (
            <section className="preview-entry">
              <b>Vista previa sin conexión</b>
              <p>
                Recorre las pantallas sin introducir credenciales. No se
                consultan ni guardan registros.
              </p>
              <div className="actions">
                {["administrador", "supervisor"].map((role) => (
                  <button
                    key={role}
                    className="secondary"
                    onClick={() => {
                      sessionStorage.setItem(SESSION, "preview-" + role);
                      setToken("preview-" + role);
                      setMessage(null);
                    }}
                  >
                    Ver como {role}
                  </button>
                ))}
              </div>
            </section>
          )}
          {message && (
            <p role="alert" className="notice error">
              {message.text}
            </p>
          )}
          <p className="muted">Solicita tu acceso al administrador.</p>
        </section>
      </main>
    );
  return (
    <div className={`app ${menuOpen ? "menu-open" : ""}`}>
      <aside>
        <div className="brand"><b>h<span>.</span></b><span>HIMATEX<small>Gestión y producción textil</small></span></div>
        <div className="workspace-label"><span className="status-dot"/> Espacio de trabajo <span>⌄</span></div>
        <nav aria-label="Navegación principal">
          {routeGroups.map(group=><details className="nav-group" key={group.name} open>
            <summary><Icon name={group.icon}/><span>{group.name}</span><b>⌄</b></summary>
            {group.pages.filter(([p])=>nav.includes(p)).map(([p,label])=><button key={p} title={`${group.name}: ${label}`} aria-current={route===p?'page':undefined} className={route===p?'active':''} onClick={()=>setPage(p)}><span className="nav-dot"/>{label}{route===p&&<span className="active-mark"/>}</button>)}
          </details>)}
        </nav>
        <div className="aside-bottom">
          <span>
            {me?.username}
            <br />
            {me?.role}
          </span>
          <button onClick={resetSession}>Cerrar sesión</button>
        </div>
      </aside>
      <main>
        <div className="topbar"><button className="mobile-menu" aria-label="Abrir menú" onClick={()=>setMenuOpen(!menuOpen)}>☰</button><span className="breadcrumb">Himatex <span>/</span> {routeGroups.find(g=>g.pages.some(p=>p[0]===route))?.name}</span><div className="global-search"><span>⌕</span><input aria-label="Buscar módulo" placeholder="Buscar módulo…" value={navSearch} onChange={e=>setNavSearch(e.target.value)}/>{navSearch&&<div className="search-results">{routeGroups.flatMap(g=>g.pages.map(p=>({...g,key:p[0],label:p[1]}))).filter(p=>nav.includes(p.key)&&`${p.name} ${p.label}`.toLowerCase().includes(navSearch.toLowerCase())).map(p=><button key={p.key} onClick={()=>{setPage(p.key);setNavSearch('');}}>{p.name} · {p.label}</button>)}</div>}</div><span className="profile-avatar">{me?.role==='administrador'?'AD':'SU'}</span><div className="profile-info"><b>{me?.role==='administrador'?'Administrador':'Supervisor'}</b><small>{me?.username}</small></div></div>
        <header><div><span className="eyebrow">SISTEMA-HIMATEX</span><h1>{pageName(route)}</h1><p className="page-subtitle">{route==='Dashboard'?'Una visión clara de tu operación, en un solo lugar.':route.startsWith('prendas-out')?'Salidas distintas de ventas: bajas, donaciones y otros movimientos.':'Administra, consulta y da seguimiento a tu información.'}</p></div><button className="secondary" disabled={busy} onClick={()=>load().catch(fail)}>↻ Actualizar</button></header>
        {PREVIEW && (
          <div className="preview-ribbon">
            <b>Vista previa · sin datos cargados</b>
            <span>
              Navegación visual. Guardar, confirmar, exportar y calcular
              requieren la versión conectada.
            </span>
          </div>
        )}
        {message && (
          <p role="alert" className={`notice ${message.type}`}>
            {message.text}
          </p>
        )}
        {page === "Dashboard" && (
          <>
            <p className="intro">
              Lana disponible, producción en curso y ventas registradas.
            </p>
            <div className="metrics">
              {[
                ["Ventas del mes", money(data.dashboard.monthly_sales || 0)],
                ["Prendas vendidas", data.dashboard.monthly_units || 0],
                ["Prendas disponibles", data.dashboard.finished_units || 0],
                ["Órdenes activas", data.dashboard.active_orders || 0],
              ].map(([k, v]) => (
                <section className="card metric" key={k}>
                  <span>{k}</span>
                  <strong>{PREVIEW ? "—" : v}</strong>
                </section>
              ))}
            </div>
            <div className="dashboard-charts"><section className="card sales-chart"><div className="section-heading"><div><h3>Actividad comercial</h3><small>Unidades por fecha · últimas 200 líneas de venta</small></div><span className="pill">Ventas registradas</span></div>{data.sales.length?<div className="bar-chart">{Object.entries(data.sales.reduce((a,r)=>({...a,[r.date]:(a[r.date]||0)+Number(r.quantity)}),{})).sort(([a],[b])=>a.localeCompare(b)).slice(-12).map(([date,q],i,all)=><div className="bar-column" key={date} title={`${date}: ${q} prendas`}><b>{q}</b><div style={{height:Math.max(4,130*q/Math.max(...all.map(x=>x[1])))}}/><small>{date.slice(5)}</small></div>)}</div>:<div className="chart-empty"><Icon name="chart"/><b>Tu actividad aparecerá aquí</b><p>Registra una venta confirmada para consultar la evolución de unidades.</p></div>}</section><section className="card operation-chart"><h3>Estado de producción</h3><div className="donut" style={{'--progress':`${data.production.length?100*data.production.filter(x=>x.status==='terminada').length/data.production.length:0}%`}}><span><b>{data.production.length}</b><small>órdenes</small></span></div><div className="legend"><span><i/>En seguimiento: {data.production.filter(x=>!['terminada','cancelada'].includes(x.status)).length}</span><span><i/>Terminadas: {data.production.filter(x=>x.status==='terminada').length}</span></div></section></div>
            <div className="quick-actions"><span>Accesos rápidos</span>{[['insumos-in','Registrar ingreso'],['Producción','Crear orden'],['Ventas','Registrar venta']].map(([key,label])=><button key={key} onClick={()=>setPage(key)}>{label} <b>↗</b></button>)}</div>
            <div className="two-columns">
              <section className="card">
                <h3>Disponibilidad de lana</h3>
                {data.materials.length ? (
                  data.materials.map((x) => (
                    <div className="stock-row" key={x.id}>
                      <span>
                        {x.name} · {x.color}
                        <small>{x.code}</small>
                      </span>
                      <b
                        className={
                          Number(x.stock) < Number(x.minimum)
                            ? "negative"
                            : "positive"
                        }
                      >
                        {num(x.stock)} kg
                      </b>
                    </div>
                  ))
                ) : (
                  <p className="muted">
                    Registra tu catálogo e ingresos para consultar las
                    existencias.
                  </p>
                )}
              </section>
              <section className="card">
                <h3>Productos con más unidades vendidas</h3>
                {Object.entries(
                  data.sales.reduce(
                    (a, s) => ({
                      ...a,
                      [s.product_id]: (a[s.product_id] || 0) + s.quantity,
                    }),
                    {},
                  ),
                )
                  .sort((a, b) => b[1] - a[1])
                  .slice(0, 5)
                  .map(([id, q]) => (
                    <div className="stock-row" key={id}>
                      <span>{pName(id)}</span>
                      <b>{q}</b>
                    </div>
                  ))}
                <p className="muted">
                  Calculado sobre las últimas 200 ventas consultadas. Las
                  exportaciones incluyen el historial completo.
                </p>
                <p className="notice warning">
                  Fichas pendientes de validar:{" "}
                  {data.dashboard.pending_recipes || 0}
                </p>
              </section>
            </div>
          </>
        )}
        {page === "Productos" && (
          <>
            {admin && (
              <Form
                title="Registrar producto / variante"
                onSubmit={(v) =>
                  run(() => send("/products", { ...v, size: v.size || null }))
                }
              >
                <Field label="Código único" name="sku" maxLength="60" />
                <Field
                  label="Nombre de la prenda"
                  name="name"
                  maxLength="120"
                />
                <CatalogSelect
                  kind="categoria"
                  label="Categoría"
                  name="category"
                />
                <CatalogSelect kind="modelo" label="Modelo" name="model" />
                <CatalogSelect
                  kind="color"
                  label="Color o combinación"
                  name="color"
                />
                <Field
                  label="Talla institucional (opcional)"
                  name="size"
                  required={false}
                />
                <Field
                  label="Precio de referencia por unidad (Bs)"
                  name="price"
                  type="number"
                  min="0"
                  step="0.01"
                />
                <p className="muted">
                  Venta por unidad o docena. El catálogo no genera existencias.
                </p>
              </Form>
            )}
            <Field
              label="Buscar producto"
              value={filter}
              onChange={(e) => setFilter(e.target.value)}
              required={false}
            />
            <Grid
              heads={[
                "Código",
                "Producto",
                "Modelo / color",
                "Precio referencia",
                "Existencias",
                "Acción",
              ]}
              rows={data.products
                .filter((x) =>
                  `${x.sku} ${x.name} ${x.color}`
                    .toLowerCase()
                    .includes(filter.toLowerCase()),
                )
                .map((x) => [
                  x.sku,
                  <>
                    {x.name}
                    <small>
                      {x.category} {x.size || ""}
                    </small>
                  </>,
                  `${x.model} / ${x.color}`,
                  money(x.price),
                  `${x.stock} unidades`,
                  admin ? (
                    <button onClick={() => setModal({ product: x })}>
                      Editar
                    </button>
                  ) : (
                    "—"
                  ),
                ])}
            />
          </>
        )}
        {page === "Lana" && (
          <>
            {admin && (
              <Form
                title="Registrar lana"
                onSubmit={(v) =>
                  run(() => send("/materials", { ...v, unit: "kg", cost: 0 }))
                }
              >
                <Field label="Código único de lana" name="code" />
                <Field label="Nombre / tipo" name="name" />
                <CatalogSelect
                  kind="color"
                  label="Color / código del fabricante"
                  name="color"
                />
                <Field
                  label="Mínimo de alerta (kg)"
                  name="minimum"
                  type="number"
                  step="0.0001"
                  min="0"
                  defaultValue="0"
                />
                <p className="muted">
                  Unidad base: kilogramo. Compras y cantidades se registran en
                  Inventario.
                </p>
              </Form>
            )}
            <Grid
              heads={[
                "Código",
                "Lana",
                "Color",
                "Disponible kg",
                "Mínimo kg",
                "Acción",
              ]}
              rows={data.materials.map((x) => [
                x.code,
                x.name,
                
(() => {
    const color = catalog("color").find(
        (c) => c.name === x.color
    );

    return color ? (
        <div className="color-reference">
            <Swatch hex={color.color_hex} />
            <span>
                {colorLabel(color, data.catalogs)}
            </span>
        </div>
    ) : x.color;
})(),
                num(x.stock),
                num(x.minimum),
                admin ? (
                  <button onClick={() => setModal({ material: x })}>
                    Editar
                  </button>
                ) : (
                  "—"
                ),
              ])}
            />
          </>
        )}
        {page === "Fichas técnicas" && (
          <section className="card">
            <h3>Consumo estándar por una prenda</h3>
            <Select
              label="Producto"
              items={productItems}
              value={recipeId}
              onChange={(e) => setRecipeId(e.target.value)}
            />
            {recipeId && (
              <>
                <p className="muted">
                  Utiliza consumos medidos. Los cambios futuros no alterarán la
                  ficha copiada en órdenes anteriores.
                </p>
                {lines.map((l, i) => (
                  <div className="recipe-line" key={i}>
                    <Select
                      label="Lana"
                      items={materialItems}
                      value={l.material_id}
                      onChange={(e) =>
                        setLines(
                          lines.map((a, j) =>
                            j === i
                              ? { ...a, material_id: Number(e.target.value) }
                              : a,
                          ),
                        )
                      }
                      disabled={!admin}
                    />
                    <Field
                      label="Cantidad kg por prenda"
                      type="number"
                      min="0.0001"
                      step="0.0001"
                      value={l.quantity}
                      disabled={!admin}
                      onChange={(e) =>
                        setLines(
                          lines.map((a, j) =>
                            i === j ? { ...a, quantity: e.target.value } : a,
                          ),
                        )
                      }
                    />
                    {admin && (
                      <button
                        onClick={() =>
                          setLines(lines.filter((_, j) => i !== j))
                        }
                      >
                        Quitar
                      </button>
                    )}
                  </div>
                ))}
                {admin && (
                  <>
                    <button
                      onClick={() =>
                        setLines([...lines, { material_id: "", quantity: "" }])
                      }
                    >
                      + Agregar lana
                    </button>
                    <label className="check">
                      <input
                        type="checkbox"
                        checked={confirmed}
                        onChange={(e) => setConfirmed(e.target.checked)}
                      />
                      Consumos medidos y verificados con la empresa
                    </label>
                    <button
                      disabled={busy}
                      className="primary"
                      onClick={() =>
                        run(() =>
                          send(
                            `/products/${recipeId}/recipe`,
                            {
                              confirmed,
                              lines: lines.map((x) => ({
                                material_id: Number(x.material_id),
                                quantity: x.quantity,
                              })),
                            },
                            "PUT",
                          ),
                        ).catch(() => {})
                      }
                    >
                      Guardar ficha
                    </button>
                  </>
                )}
              </>
            )}
          </section>
        )}
        {["Inventario", "Ventas"].includes(page) && (
          <>
            <div className="tabs">
              {(page === "Ventas"
                ? ["venta"]
                : (warehouseKinds[route] || Object.keys(titles).filter((k) => k !== "venta"))
              ).map((k) => (
                <button
                  key={k}
                  className={doc.kind === k ? "primary" : ""}
                  onClick={() => startDoc(k)}
                >
                  {titles[k]}
                </button>
              ))}
            </div>
            {page === "Ventas" && doc.kind !== "venta" ? (
              <button onClick={() => startDoc("venta")}>Preparar venta</button>
            ) : (
              <section className="card">
                <div className="section-heading">
                  <h3>
                    {titles[doc.kind]} {docId ? `· DOC-${docId}` : ""}
                  </h3>
                  <span className="pill">Borrador · sin efecto en stock</span>
                </div>
                <div className="form-grid">
                  <Field
                    label="Fecha de operación"
                    type="date"
                    max={today()}
                    value={doc.date}
                    onChange={(e) => setDoc({ ...doc, date: e.target.value })}
                  />
                  <Field
                    label="Referencia / documento de origen"
                    value={doc.reference}
                    onChange={(e) =>
                      setDoc({ ...doc, reference: e.target.value })
                    }
                    required={false}
                  />
                  {["compra_lana", "venta"].includes(doc.kind) && (
                    <div className="select-add">
                      <Select
                        label={
                          doc.kind === "venta"
                            ? "Cliente (opcional)"
                            : "Proveedor"
                        }
                        required={doc.kind !== "venta"}
                        items={catalog(
                          doc.kind === "venta" ? "cliente" : "proveedor",
                        )}
                        value={doc.party_id || ""}
                        onChange={(e) =>
                          setDoc({
                            ...doc,
                            party_id: Number(e.target.value) || null,
                          })
                        }
                      />
                      <button
                        onClick={() =>
                          setModal(
                            doc.kind === "venta" ? "cliente" : "proveedor",
                          )
                        }
                      >
                        +
                      </button>
                    </div>
                  )}
                  {[
                    "salida_lana",
                    "devolucion_lana",
                    "recepcion_produccion",
                  ].includes(doc.kind) && (
                    <Select
                      label="Orden de producción"
                      items={data.production
                        .filter(
                          (o) => !["terminada", "cancelada"].includes(o.status),
                        )
                        .map((o) => ({
                          id: o.id,
                          label: `OP-${o.id} · ${pName(o.product_id)} · pendiente ${o.quantity - o.received}`,
                        }))}
                      value={doc.order_id || ""}
                      onChange={(e) => chooseOrder(e.target.value)}
                    />
                  )}
                  <Field
                    label={doc.kind==="salida_prendas"?"Motivo de salida (baja, donación u otro)":"Notas / motivo de sustitución o diferencia"}
                    required={doc.kind === "salida_prendas"}
                    minLength={doc.kind === "salida_prendas" ? 5 : undefined}
                    list={doc.kind === "salida_prendas" ? "motivos-salida" : undefined}
                    value={doc.notes}
                    onChange={(e) => setDoc({ ...doc, notes: e.target.value })}
                  />
                </div>
                <datalist id="motivos-salida">{catalog("motivo_salida").map(x=><option key={x.id} value={x.name}/>)}</datalist>
                <h3>Detalle del documento</h3>
                <div className="form-grid">
                  <Select
                    label={
                      [
                        "inicial_lana",
                        "compra_lana",
                        "salida_lana",
                        "devolucion_lana",
                      ].includes(doc.kind)
                        ? "Lana"
                        : "Producto"
                    }
                    items={
                      [
                        "inicial_lana",
                        "compra_lana",
                        "salida_lana",
                        "devolucion_lana",
                      ].includes(doc.kind)
                        ? materialItems
                        : productItems
                    }
                    value={line.item_id}
                    onChange={(e) => changeLineItem(e.target.value)}
                  />
                  <Field
                    label={bagMode ? "Cantidad de bolsas" : "Cantidad"}
                    type="number"
                    min={woolDoc && !bagMode ? "0.0001" : "1"}
                    step={woolDoc && !bagMode ? "0.0001" : "1"}
                    value={line.quantity}
                    onChange={(e) =>
                      setLine({ ...line, quantity: e.target.value })
                    }
                  />
                  <Field label="Unidad">
                    <select
                      value={line.unit}
                      onChange={(e) => changeLineUnit(e.target.value)}
                    >
                      {[
                        "inicial_lana",
                        "compra_lana",
                        "salida_lana",
                        "devolucion_lana",
                      ].includes(doc.kind) ? (
                        <>
                          <option value="kg">kg</option>
                          {doc.kind === "compra_lana" && <option value="bolsa" disabled={!canBuyBag}>Bolsa</option>}
                        </>
                      ) : (
                        <>
                          <option value="unidad">Unidad</option>
                          {doc.kind === "venta" && (
                            <option value="docena">Docena (12 unidades)</option>
                          )}
                        </>
                      )}
                    </select>
                  </Field>
                  {["venta", "compra_lana", "inicial_lana"].includes(
                    doc.kind,
                  ) && (
                    <Field
                      label={
                        doc.kind === "venta"
                          ? "Precio por unidad o docena elegida (Bs)"
                          : bagMode ? "Costo real por bolsa (Bs)" : "Costo por kg (Bs)"
                      }
                      type="number"
                      min="0"
                      step="0.01"
                      value={line.price}
                      onChange={(e) =>
                        setLine({ ...line, price: e.target.value })
                      }
                    />
                  )}
                  {doc.kind === "compra_lana" && selectedMaterial && <>
                    <Field label="Fabricante" value={selectedMaker?.name || "Sin identificar"} readOnly required={false}/>
                    <Field label="Peso referencial por bolsa (kg)" value={selectedMaker?.bag_weight_kg == null ? "Sin configurar" : num(selectedMaker.bag_weight_kg)} readOnly required={false}/>
                    <Field label="Precio referencial por bolsa (Bs)" value={selectedMaker?.bag_reference_price == null ? "Sin configurar" : money(selectedMaker.bag_reference_price)} readOnly required={false}/>
                    {!canBuyBag && <p className="muted">Para comprar por bolsa, configura un fabricante activo con peso por bolsa. Puedes continuar en kg.</p>}
                    {bagMode && canBuyBag && <>
                      <Field label="Equivalencia en kg" value={num(Number(line.quantity) * Number(selectedMaker.bag_weight_kg))} readOnly required={false}/>
                      <Field label="Costo equivalente por kg (Bs, aproximado)" value={money(Number(line.price) / Number(selectedMaker.bag_weight_kg))} readOnly required={false}/>
                      <Field label="Importe total (Bs)" value={money(Number(line.quantity) * Number(line.price))} readOnly required={false}/>
                      <p className="muted">El precio referencial es editable en el campo de costo real. Las existencias se registran en kg.</p>
                    </>}
                  </>}
                </div>
                <button
                  onClick={() => {
                    if (!line.item_id || !Number.isFinite(Number(line.quantity)) || Number(line.quantity) <= 0)
                      return setMessage({
                        type: "error",
                        text: "Selecciona un artículo y una cantidad positiva.",
                      });
                    if (bagMode && (!canBuyBag || !Number.isInteger(Number(line.quantity)) || Number(line.quantity) * Number(selectedMaker?.bag_weight_kg) >= 10000000000 || !Number.isFinite(Number(line.price)) || Number(line.price) <= 0 || !/^\d{1,10}(?:\.\d{1,2})?$/.test(String(line.price))))
                      return setMessage({type: "error", text: "Ingresa bolsas enteras, peso configurado y costo positivo por bolsa (hasta dos decimales), dentro de los límites permitidos."});
                    if (
                      doc.lines.some((x) => x.item_id === Number(line.item_id))
                    )
                      return setMessage({
                        type: "error",
                        text: "El artículo ya está en el detalle. Quita la fila para cambiar la cantidad.",
                      });
                    setDoc({
                      ...doc,
                      lines: [
                        ...doc.lines,
                        { ...line, item_id: Number(line.item_id), ...(bagMode ? {bag_weight_kg: String(selectedMaker.bag_weight_kg)} : {}) },
                      ],
                    });
                    setLine(blankLine(doc.kind));
                  }}
                >
                  + Agregar al detalle
                </button>
                <Grid
                  heads={[
                    "Artículo",
                    "Cantidad",
                    "Unidad",
                    "Precio Bs",
                    "Importe Bs",
                    "",
                  ]}
                  rows={doc.lines.map((x, i) => [
                    [
                      "inicial_lana",
                      "compra_lana",
                      "salida_lana",
                      "devolucion_lana",
                    ].includes(doc.kind)
                      ? mName(x.item_id)
                      : pName(x.item_id),
                    x.quantity,
                    x.unit === "bolsa" ? `Bolsa · ${num(x.bag_weight_kg)} kg c/u · ${num(Number(x.quantity) * Number(x.bag_weight_kg))} kg total` : x.unit,
                    money(x.price),
                    money(Number(x.quantity) * Number(x.price)),
                    <button
                      onClick={() =>
                        setDoc({
                          ...doc,
                          lines: doc.lines.filter((_, j) => i !== j),
                        })
                      }
                    >
                      Quitar
                    </button>,
                  ])}
                />
                <div className="actions">
                  <button
                    disabled={busy || !doc.lines.length}
                    className="primary"
                    onClick={() =>
                      run(async () => {
                        const d = await send(
                          docId ? `/documents/${docId}` : "/documents",
                          doc,
                          docId ? "PUT" : "POST",
                        );
                        setDocId(d.id);
                        return d;
                      }).catch(() => {})
                    }
                  >
                    Guardar borrador
                  </button>
                  <button
                    disabled={busy || !doc.lines.length}
                    onClick={() =>
                      run(async () => {
                        const d = await send(
                          docId ? `/documents/${docId}` : "/documents",
                          doc,
                          docId ? "PUT" : "POST",
                        );
                        setDocId(d.id);
                        await send(`/documents/${d.id}/confirm`, {});
                        startDoc(doc.kind);
                      }).catch(() => {})
                    }
                  >
                    Confirmar y registrar movimiento
                  </button>
                </div>
                <p className="muted">
                  La confirmación modifica existencias. Los documentos
                  confirmados no se pueden editar ni borrar.
                </p>
              </section>
            )}
            <h3>Documentos registrados</h3>
            <Grid
              heads={["Documento", "Operación", "Fecha", "Estado", "Acciones"]}
              rows={data.documents
                .filter((d) =>
                  page === "Ventas" ? d.kind === "venta" : (warehouseKinds[route] || []).includes(d.kind),
                )
                .map((d) => [
                  `DOC-${d.id}`,
                  titles[d.kind],
                  d.date,
                  <span className="pill">{d.status}</span>,
                  <div className="actions">
                    {d.status === "borrador" && (
                      <>
                        <button
                          onClick={() => {
                            setDoc({
                              request_key: d.request_key,
                              kind: d.kind,
                              date: d.date,
                              reference: d.reference,
                              notes: d.notes,
                              party_id: d.party_id,
                              order_id: d.order_id,
                              lines: d.lines,
                            });
                            setDocId(d.id);
                            setLine(blankLine(d.kind));
                          }}
                        >
                          Retomar
                        </button>
                        <button
                          disabled={busy}
                          onClick={() =>
                            run(() =>
                              send(`/documents/${d.id}/discard`, {}),
                            ).catch(() => {})
                          }
                        >
                          Descartar
                        </button>
                      </>
                    )}
                    <button
                      onClick={() =>
                        download(
                          `/documents/${d.id}/pdf`,
                          `DOC-${d.id}.pdf`,
                        ).catch(fail)
                      }
                    >
                      PDF
                    </button>
                  </div>,
                ])}
            />
          </>
        )}
        {page === "Producción" && (
          <>
            {can("ordenes") && (
              <Form
                title="Emitir orden de producción"
                button="Crear orden"
                onSubmit={(v) =>
                  run(() =>
                    send("/production", {
                      ...v,
                      product_id: Number(v.product_id),
                      quantity: Number(v.quantity),
                    }),
                  )
                }
              >
                <Select
                  label="Producto con ficha confirmada"
                  name="product_id"
                  items={productItems.filter(
                    (p) =>
                      data.products.find((x) => x.id === p.id)
                        ?.recipe_confirmed,
                  )}
                />
                <Field
                  label="Cantidad de prendas"
                  name="quantity"
                  type="number"
                  step="1"
                  min="1"
                />
                <Field label="Responsable de producción" name="responsible" />
                <p className="muted">
                  La orden copia la ficha. La lana se descuenta al confirmar su
                  entrega.
                </p>
              </Form>
            )}
            <Grid
              heads={[
                "Orden",
                "Producto",
                "Ordenadas",
                "Recibidas",
                "Pendientes",
                "Estado",
                "Acciones",
              ]}
              rows={data.production.map((o) => [
                `OP-${o.id}`,
                pName(o.product_id),
                o.quantity,
                o.received,
                o.quantity - o.received,
                <>
                  {o.status}
                  <small>{o.responsible}</small>
                </>,
                <div className="actions">
                  <button
                    onClick={() =>
                      api(`/production/${o.id}/consumption`)
                        .then(setConsumption)
                        .catch(fail)
                    }
                  >
                    Detalle
                  </button>
                  {can("almacen") &&
                    !["terminada", "cancelada"].includes(o.status) && (
                      <button
                        onClick={() => {
                          startDoc(
                            o.status === "pendiente"
                              ? "salida_lana"
                              : "recepcion_produccion",
                          );
                          setPage("Inventario");
                        }}
                      >
                        Registrar movimiento
                      </button>
                    )}
                  {can("ordenes") &&
                    !["terminada", "cancelada"].includes(o.status) && (
                      <button onClick={() => setModal({ close: o.id })}>
                        Cerrar / conciliar
                      </button>
                    )}
                </div>,
              ])}
            />
            {consumption && (
              <section className="card">
                <h3>OP-{consumption.order.id} · materiales</h3>
                <Grid
                  heads={[
                    "Lana",
                    "Estándar kg",
                    "Entrega neta kg",
                    "Por prenda recibida kg",
                  ]}
                  rows={consumption.materials.map((x) => [
                    mName(x.material_id),
                    num(x.standard),
                    num(x.net_delivered),
                    x.per_received === null
                      ? "Pendiente de cierre"
                      : num(x.per_received),
                  ])}
                />
                <p className="muted">{consumption.note}</p>
                <p>{consumption.order.close_reason}</p>
              </section>
            )}
          </>
        )}
        {["Clientes", "Proveedores", "Parámetros"].includes(page) && (
          <>
            {page === "Parámetros" && <div className="parameter-tabs" role="group" aria-label="Tipos de parámetros">{parameterTypes.map(([kind,label])=><button key={kind} type="button" aria-pressed={parameterKind===kind} onClick={()=>{setParameterKind(kind);setColorSearch("");}}>{label}</button>)}</div>}
            {(admin || (page === "Clientes" && can("ventas"))) && (
              <Form
                key={page === "Parámetros" ? parameterKind : page}
                title={
                  page === "Parámetros"
                    ? "Añadir parámetro"
                    : `Registrar ${page === "Clientes" ? "cliente" : "proveedor"}`
                }
                onSubmit={(v) =>
                  run(() =>
                    send("/catalogs", page === "Parámetros" && v.kind === "color" ? colorPayload(v) : page === "Parámetros" && v.kind === "fabricante" ? manufacturerPayload(v) : {
                      ...v,
                      kind:
                        page === "Clientes"
                          ? "cliente"
                          : page === "Proveedores"
                            ? "proveedor"
                            : v.kind,
                    }),
                  )
                }
              >
                {page === "Parámetros" && (
                  <Field label="Tipo">
                    <select name="kind" value={parameterKind} onChange={e=>{setParameterKind(e.target.value);setColorSearch("");}}>
                      <option value="categoria">Categoría</option>
                      <option value="modelo">Modelo</option>
                      <option value="color">Color / código de fabricante</option><option value="unidad">Unidad de medida (referencia)</option><option value="fabricante">Fabricante</option><option value="motivo_salida">Motivo de salida</option>
                    </select>
                  </Field>
                )}
                {page === "Parámetros" && parameterKind === "color" ? <ColorFields makers={catalog("fabricante")}/> : <Field label="Nombre" name="name" />}
                {page === "Parámetros" && parameterKind === "fabricante" && <ManufacturerFields/>}
                {(page !== "Parámetros" && typeof modal !== "string" || ["cliente","proveedor"].includes(modal)) && <Field label="Contacto (opcional)" name="contact" required={false}/>}
              </Form>
            )}
            {page === "Parámetros" && <Field label="Buscar parámetro por código, nombre o fabricante" required={false} value={colorSearch} onChange={e=>setColorSearch(e.target.value)}/>}
            <Grid
              heads={page === "Parámetros" ? (parameterKind === "color" ? ["Código", "Color", "Fabricante", "Referencia visual", "Estado", "Acción"] : parameterKind === "fabricante" ? ["Nombre", "Peso por bolsa (kg)", "Precio por bolsa (Bs)", "Estado", "Acción"] : ["Nombre", "Estado", "Acción"]) : ["Tipo", "Nombre", "Contacto", "Estado", "Acción"]}
              rows={data.catalogs
                .filter((x) =>
                  page === "Clientes"
                    ? x.kind === "cliente"
                    : page === "Proveedores"
                      ? x.kind === "proveedor"
                      : x.kind === parameterKind,
                )
                .filter(x=>page !== "Parámetros" || `${x.kind} ${colorLabel(x,data.catalogs)} ${x.name}`.toLowerCase().includes(colorSearch.toLowerCase()))
                .map((x) => [
                  ...(page === "Parámetros" ? (parameterKind === "color" ? [x.color_code || "—", x.color_name || x.name, data.catalogs.find(m=>m.id===x.manufacturer_id)?.name || "Por confirmar", <div className="color-reference"><Swatch hex={x.color_hex}/>{validHex(x.color_hex) && <span>{x.color_hex.toUpperCase()}</span>}</div>] : parameterKind === "fabricante" ? [x.name, x.bag_weight_kg == null ? "Sin configurar" : num(x.bag_weight_kg), x.bag_reference_price == null ? "Sin configurar" : money(x.bag_reference_price)] : [x.name]) : [x.kind,x.name,x.contact]),
                  x.active ? "Activo" : "Inactivo",
                  admin ? (
                    <div className="actions">{x.kind === "color" && <button onClick={()=>setModal({color:x})}>Editar color</button>}{x.kind === "fabricante" && <button onClick={()=>setModal({manufacturer:x})}>Editar fabricante</button>}
                    <button
                      onClick={() =>
                        run(() =>
                          send(
                            `/catalogs/${x.id}`,
                            {
                              kind: x.kind,
                              name: x.name,
                              contact: x.contact,
                              active: !x.active,
                            },
                            "PUT",
                          ),
                        ).catch(() => {})
                      }
                    >
                      {x.active ? "Desactivar" : "Activar"}
                    </button></div>
                  ) : (
                    "—"
                  ),
                ])}
            />
          </>
        )}
        {page === "Reportes" && (
          <>
            <section className="card">
              <h3>Kardex físico · {route === "kardex-insumos" ? "insumos" : "producto terminado"}</h3>
              <div className="form-grid">
                <Field label="Inventario">
                  <select
                    value={reportChoice.kind}
                    onChange={(e) => {
                      setReportChoice({ kind: e.target.value, item_id: "" });
                      setReport(null);
                    }}
                  >
                    <option value="material">Lana</option>
                    <option value="producto">Prendas terminadas</option>
                  </select>
                </Field>
                <Select
                  label="Artículo"
                  items={
                    reportChoice.kind === "material"
                      ? materialItems
                      : productItems
                  }
                  value={reportChoice.item_id}
                  onChange={(e) => {
                    setReportChoice({
                      ...reportChoice,
                      item_id: e.target.value,
                    });
                    setReport(null);
                  }}
                />
              </div>
              <div className="actions">
                <button
                  disabled={!reportChoice.item_id}
                  onClick={() =>
                    api(
                      `/reports/kardex?kind=${reportChoice.kind}&item_id=${reportChoice.item_id}`,
                    )
                      .then(setReport)
                      .catch(fail)
                  }
                >
                  Consultar
                </button>
                <button
                  disabled={!reportChoice.item_id}
                  onClick={() =>
                    download(
                      `/reports/kardex.pdf?kind=${reportChoice.kind}&item_id=${reportChoice.item_id}`,
                      "kardex.pdf",
                    ).catch(fail)
                  }
                >
                  Descargar PDF
                </button>
                <button
                  onClick={() =>
                    download("/sales/export", "ventas.csv").catch(fail)
                  }
                >
                  Exportar ventas CSV
                </button>
              </div>
              {report && (
                <>
                  <p>
                    Saldo:{" "}
                    <strong>
                      {num(report.balance)} {report.unit}
                    </strong>
                  </p>
                  <Grid
                    heads={[
                      "Fecha de registro",
                      "Referencia",
                      "Entrada",
                      "Salida",
                      "Saldo",
                    ]}
                    rows={report.rows.map((r) => [
                      r.date.slice(0, 16),
                      r.reference,
                      num(r.incoming),
                      num(r.outgoing),
                      num(r.balance),
                    ])}
                  />
                </>
              )}
            </section>
            <section className="card">
              <h3>Valoración de lana · PEPS</h3>
              <p className="muted">
                Requiere costos positivos en todos los ingresos. Orden de
                confirmación; devoluciones desde la última capa entregada a la
                orden. Esta convención debe revisarse con el responsable.
              </p>
              <div className="actions">
                <button
                  disabled={
                    reportChoice.kind !== "material" || !reportChoice.item_id
                  }
                  onClick={() =>
                    api(`/reports/wool-valued?item_id=${reportChoice.item_id}`)
                      .then(setValued)
                      .catch(fail)
                  }
                >
                  Consultar valorado
                </button>
                <button
                  disabled={
                    reportChoice.kind !== "material" || !reportChoice.item_id
                  }
                  onClick={() =>
                    download(
                      `/reports/wool-valued.pdf?item_id=${reportChoice.item_id}`,
                      "kardex-lana-valorado.pdf",
                    ).catch(fail)
                  }
                >
                  PDF valorado
                </button>
              </div>
              {valued && (
                <>
                  <p>
                    {valued.item.name} · saldo {money(valued.balance_value)}
                  </p>
                  <Grid
                    heads={[
                      "Documento",
                      "Entrada kg",
                      "Salida kg",
                      "Valor movimiento",
                      "Saldo kg",
                      "Saldo Bs",
                    ]}
                    rows={valued.rows.map((r) => [
                      r.document,
                      num(r.incoming),
                      num(r.outgoing),
                      money(r.movement_value),
                      num(r.balance),
                      money(r.balance_value),
                    ])}
                  />
                </>
              )}
              <p className="notice warning">
                La valoración de prendas terminadas requiere validar los costos
                de fabricación. El precio de venta no representa el costo del
                inventario.
              </p>
            </section>
            {admin && (
              <>
                <h3>Historial de acciones</h3>
                <Grid
                  heads={["Fecha", "Usuario ID", "Acción", "Detalle"]}
                  rows={audit.map((x) => [
                    x.created_at.slice(0, 16),
                    x.user_id,
                    x.action,
                    x.detail,
                  ])}
                />
              </>
            )}
          </>
        )}
        {page === "Planificación" && (
          <>
            <p className="intro">
              De las ventas históricas a las cantidades por producir y la lana
              necesaria.
            </p>
            <div
              className="tabs"
              role="tablist"
              aria-label="Proceso predictivo"
            >
              {["Predicción", "Planificación", "Validación"].map((tab) => (
                <button
                  role="tab"
                  aria-selected={forecastTab === tab}
                  key={tab}
                  className={forecastTab === tab ? "primary" : ""}
                  onClick={() => setForecastTab(tab)}
                >
                  {tab}
                </button>
              ))}
            </div>
            <p className="notice warning">
              Versión de revisión: no se han incorporado registros de la empresa
              ni se ha entrenado un modelo. Los resultados se habilitarán en la
              siguiente etapa, después de verificar los datos.
            </p>
            {forecastTab === "Predicción" && (
              <>
                <section className="card">
                  <div className="section-heading">
                    <h3>Preparar predicción de ventas</h3>
                    <span className="pill">Pendiente de datos</span>
                  </div>
                  <div className="form-grid">
                    <Select label="Producto o variante" items={productItems} />
                    <Field
                      label="Periodo a pronosticar"
                      type="month"
                      required={false}
                    />
                    <Field label="Horizonte">
                      <select>
                        <option>Un periodo siguiente</option>
                      </select>
                    </Field>
                  </div>
                  <button
                    className="primary"
                    disabled
                    title="Se habilitará con historial verificado y modelo evaluado"
                  >
                    Generar predicción
                  </button>
                  <p className="muted">
                    Se estimarán ventas observadas por producto y periodo. La
                    selección del modelo dependerá de la evaluación temporal.
                  </p>
                </section>
                <div className="metrics">
                  {[
                    "Ventas estimadas",
                    "Método seleccionado",
                    "Error de evaluación",
                    "Última evaluación",
                  ].map((label) => (
                    <section className="card metric" key={label}>
                      <span>{label}</span>
                      <strong>—</strong>
                      <small>Pendiente de evaluación</small>
                    </section>
                  ))}
                </div>
                <section className="card">
                  <h3>Historial y predicción</h3>
                  <div className="chart-empty">
                    <span>Ventas históricas y estimaciones</span>
                    <p>
                      El gráfico se mostrará cuando existan registros revisados
                      y resultados calculados.
                    </p>
                    <small>Sin puntos ni tendencias generadas</small>
                  </div>
                </section>
                <Grid
                  heads={[
                    "Producto",
                    "Periodo",
                    "Ventas estimadas",
                    "Método",
                    "Estado",
                  ]}
                  rows={[]}
                />
              </>
            )}
            {forecastTab === "Planificación" && (
              <>
                <section className="card">
                  <h3>Recomendación de producción</h3>
                  <p>
                    La estimación se relacionará con las prendas disponibles, la
                    producción pendiente y el stock de seguridad.
                  </p>
                  <div className="formula">
                    Cantidad por producir = máximo de cero y (ventas estimadas +
                    seguridad − existencias − producción pendiente)
                  </div>
                  <p className="muted">
                    Los pedidos confirmados deberán incorporarse con una regla
                    que evite contarlos dos veces dentro del pronóstico.
                  </p>
                </section>
                <Grid
                  heads={[
                    "Producto",
                    "Estimación",
                    "Existencias",
                    "Producción pendiente",
                    "Seguridad",
                    "Producción sugerida",
                  ]}
                  rows={[]}
                />
                <section className="card">
                  <h3>Requerimientos de lana</h3>
                  <p className="muted">
                    A partir de fichas técnicas con consumo medido. El peso
                    terminado de una prenda no se asumirá como consumo.
                  </p>
                  <Grid
                    heads={[
                      "Lana",
                      "Cantidad requerida kg",
                      "Disponible kg",
                      "Faltante kg",
                    ]}
                    rows={[]}
                  />
                  <button disabled>Crear orden desde la recomendación</button>
                </section>
              </>
            )}
            {forecastTab === "Validación" && (
              <>
                <section className="card">
                  <h3>Evaluación del componente predictivo</h3>
                  <p>
                    Se entrenará con el pasado y se evaluará con periodos
                    posteriores. El modelo se comparará con un método básico
                    utilizando los mismos periodos de prueba.
                  </p>
                  <div className="form-grid">
                    <Field
                      label="Periodo de entrenamiento"
                      required={false}
                      disabled
                      placeholder="Por definir con el historial"
                    />
                    <Field
                      label="Periodo de prueba"
                      required={false}
                      disabled
                      placeholder="Por definir con el historial"
                    />
                    <Field
                      label="Estado"
                      value="Sin modelo entrenado"
                      readOnly
                    />
                  </div>
                </section>
                <Grid
                  heads={[
                    "Método",
                    "MAE (unidades)",
                    "RMSE (unidades)",
                    "Periodos evaluados",
                    "Estado",
                  ]}
                  rows={[]}
                />
                <section className="card">
                  <h3>Condiciones de evaluación</h3>
                  <ul>
                    <li>
                      Verificar códigos, fechas, cantidades y continuidad del
                      historial.
                    </li>
                    <li>
                      Distinguir meses parciales, datos faltantes y ventas cero.
                    </li>
                    <li>
                      Conservar las referencias a los cuadernos originales.
                    </li>
                    <li>
                      Informar el error y las limitaciones sin prometer
                      precisión.
                    </li>
                  </ul>
                </section>
              </>
            )}
          </>
        )}
        {page === "Usuarios y permisos" && (
          <>
            <Form
              title="Crear usuario"
              onSubmit={(v) =>
                run(async () => {
                  await send("/users", v);
                  setUsers(await api("/users"));
                })
              }
            >
              <Field label="Correo electrónico" name="username" type="email" />
              <Field
                label="Contraseña inicial"
                name="password"
                type="password"
                minLength="8"
                maxLength="12"
                autoComplete="new-password"
              />
              <Field label="Cargo">
                <select name="role">
                  {["supervisor", "administrador"].map((x) => (
                    <option key={x}>{x}</option>
                  ))}
                </select>
              </Field>
              <p className="muted">
                Entre 8 y 12 caracteres: mayúscula, minúscula, número y símbolo.
              </p>
            </Form>
            <Grid
              heads={["Correo", "Cargo", "Estado", "Acceso"]}
              rows={(users?.users || []).map((x) => [
                x.username,
                <select aria-label={`Rol de ${x.username}`} value={x.role} disabled={x.id===me?.id||busy} onChange={e=>run(async()=>{await send(`/users/${x.id}/access`,{role:e.target.value,active:x.active},'PUT');setUsers(await api('/users'));}).catch(()=>{})}><option value="administrador">Administrador</option><option value="supervisor">Supervisor</option></select>,
                x.active ? "Activo" : "Inactivo",
                <button
                  disabled={x.id === me?.id}
                  onClick={() =>
                    run(async () => {
                      await send(
                        `/users/${x.id}/access`,
                        { role: x.role, active: !x.active },
                        "PUT",
                      );
                      setUsers(await api("/users"));
                    }).catch(() => {})
                  }
                >
                  {x.active ? "Desactivar" : "Activar"}
                </button>,
              ])}
            />

          </>
        )}
        {page === 'Roles' && <><section className="card"><h3>Roles y permisos del sistema</h3><p className="muted">Dos perfiles autorizados. La asignación de cuentas se realiza en Usuarios; las reglas se verifican en el servidor.</p><Grid heads={["Rol","Permisos habilitados"]} rows={Object.entries(roleList).map(([k,v])=>[<span className="pill">{k}</span>,v.join(' · ')])}/></section></>}
        {route.includes('-report-') && <><section className="card"><h3>Consulta de movimientos confirmados</h3><div className="form-grid"><Field label="Desde" type="date" required={false} value={range.start} onChange={e=>{setRange({...range,start:e.target.value});setMovementReport(null);}}/><Field label="Hasta" type="date" required={false} value={range.end} onChange={e=>{setRange({...range,end:e.target.value});setMovementReport(null);}}/></div><div className="actions"><button className="primary" onClick={()=>api(reportURL()).then(setMovementReport).catch(fail)}>Consultar movimientos</button><button className="secondary" onClick={()=>download(reportURL()+'&format=csv','movimientos-himatex.csv').catch(fail)}>Exportar CSV</button></div></section>{movementReport&&<section className="card"><h3>{num(movementReport.total_quantity)} {movementReport.unit} · Total del periodo</h3><p className="muted">{movementReport.note}</p><Grid heads={["Documento","Fecha","Operación","Artículo","Cantidad","Motivo / referencia","Responsable"]} rows={movementReport.rows.map(r=>[r.document,r.date,titles[r.kind],r.code+' · '+r.name,num(r.quantity)+' '+r.unit,r.notes||r.reference,r.responsible])}/></section>}</>}
        {page === 'stock-report' && <><div className="metrics"><section className="card metric"><span>Prendas terminadas</span><strong>{num(data.products.reduce((s,p)=>s+Number(p.stock),0))}</strong></section><section className="card metric"><span>Lana disponible</span><strong>{num(data.materials.reduce((s,p)=>s+Number(p.stock),0))} kg</strong></section></div><section className="card"><h3>Existencias de insumos</h3><Grid heads={["Código","Insumo","Color","Disponible kg","Mínimo kg","Estado"]} rows={data.materials.map(p=>[p.code,p.name,p.color,num(p.stock),num(p.minimum),<span className="pill">{Number(p.stock)<Number(p.minimum)?'Bajo mínimo':'Disponible'}</span>])}/><h3>Existencias de producto terminado</h3><Grid heads={["Código","Producto","Modelo / color","Unidades"]} rows={data.products.map(p=>[p.sku,p.name,p.model+' / '+p.color,num(p.stock)])}/></section></>}
        {page === 'sales-report' && <section className="card"><div className="section-heading"><h3>Ventas registradas</h3><button onClick={()=>download('/sales/export','ventas-himatex.csv').catch(fail)}>Exportar historial CSV</button></div><p className="muted">Vista de las últimas 200 líneas. El archivo CSV incluye el historial completo.</p><Grid heads={["Fecha","Producto","Unidades","Precio por prenda","Importe"]} rows={data.sales.map(r=>[r.date,pName(r.product_id),r.quantity,money(r.unit_price),money(r.total_amount)])}/></section>}
        <footer>
          Sistema-Himatex · Gestión, producción y control de almacenes
        </footer>
      </main>
      {modal && (
        <div className="modal-overlay">
          <section
            className="modal"
            role="dialog"
            aria-modal="true"
            aria-label="Registro"
          >
            <button className="modal-close" onClick={() => setModal(null)}>
              Cerrar
            </button>
            {typeof modal === "string" ? (
              <Form
                title={`Registrar ${modal}`}
                onSubmit={(v) =>
                  run(async () => {
                    const added = await send("/catalogs", {
                      ...(modal === "color" ? colorPayload(v) : {...v,kind:modal}),
                    });
                    setDefaults((d) => ({ ...d, [modal]: added.name }));
                    if (["cliente", "proveedor"].includes(modal))
                      setDoc((d) => ({ ...d, party_id: added.id }));
                    setModal(null);
                  })
                }
              >
                {modal === "color" ? <ColorFields makers={catalog("fabricante")}/> : <Field label="Nombre" name="name" />}
                {["cliente","proveedor"].includes(modal) && <Field label="Contacto (opcional)" name="contact" required={false}/>}
              </Form>
            ) : modal.manufacturer ? (
              <Form title="Editar fabricante" onSubmit={v=>run(async()=>{await send(`/catalogs/${modal.manufacturer.id}`,manufacturerPayload(v,modal.manufacturer),"PUT");setModal(null);})}>
                <Field label="Nombre" name="name" defaultValue={modal.manufacturer.name} readOnly/>
                <ManufacturerFields item={modal.manufacturer}/>
              </Form>
            ) : modal.color ? (
              <Form title="Editar datos del color" onSubmit={v=>run(async()=>{await send(`/catalogs/${modal.color.id}`,colorPayload(v,modal.color),"PUT");setModal(null);})}>
                <ColorFields makers={data.catalogs.filter(m=>m.kind==="fabricante" && (m.active || m.id===modal.color.manufacturer_id))} item={modal.color}/>
                <p className="muted">Se conserva la referencia histórica de los insumos y productos existentes.</p>
              </Form>
            ) : modal.product ? (
              <Form
                title="Editar producto"
                onSubmit={(v) =>
                  run(async () => {
                    await send(
                      `/products/${modal.product.id}`,
                      { ...v, size: v.size || null },
                      "PUT",
                    );
                    setModal(null);
                  })
                }
              >
                <Field
                  label="Código"
                  name="sku"
                  defaultValue={modal.product.sku}
                />
                <Field
                  label="Nombre"
                  name="name"
                  defaultValue={modal.product.name}
                />
                <Field label="Categoría">
                  <select name="category" defaultValue={modal.product.category}>
                    {catalog("categoria").map((c) => (
                      <option key={c.id}>{c.name}</option>
                    ))}
                  </select>
                </Field>
                <Field
                  label="Modelo"
                  name="model"
                  defaultValue={modal.product.model}
                />
                <Field
                  label="Color"
                  name="color"
                  defaultValue={modal.product.color}
                />
                <Field
                  label="Talla institucional"
                  name="size"
                  defaultValue={modal.product.size || ""}
                  required={false}
                />
                <Field
                  label="Precio por unidad (Bs)"
                  name="price"
                  type="number"
                  min="0"
                  step="0.01"
                  defaultValue={modal.product.price}
                />
              </Form>
            ) : modal.material ? (
              <Form
                title="Editar lana"
                onSubmit={(v) =>
                  run(async () => {
                    await send(
                      `/materials/${modal.material.id}`,
                      { ...v, unit: "kg", cost: 0 },
                      "PUT",
                    );
                    setModal(null);
                  })
                }
              >
                <Field
                  label="Código"
                  name="code"
                  defaultValue={modal.material.code}
                />
                <Field
                  label="Nombre"
                  name="name"
                  defaultValue={modal.material.name}
                />
                <Field
                  label="Color"
                  name="color"
                  defaultValue={modal.material.color}
                />
                <Field
                  label="Mínimo (kg)"
                  name="minimum"
                  type="number"
                  min="0"
                  step="0.0001"
                  defaultValue={modal.material.minimum}
                />
              </Form>
            ) : (
              <Form
                title={`Cerrar y conciliar OP-${modal.close}`}
                button="Confirmar cierre"
                onSubmit={(v) =>
                  run(async () => {
                    await send(`/production/${modal.close}/close`, v);
                    setModal(null);
                    setConsumption(null);
                  })
                }
              >
                <p className="muted">
                  Registra primero las devoluciones de lana. Documenta merma,
                  prendas pendientes o defectuosas. El cierre impide nuevas
                  recepciones.
                </p>
                <Field
                  label="Resultado de conciliación y motivo de diferencias"
                  name="reason"
                  minLength="5"
                  maxLength="300"
                />
              </Form>
            )}
          </section>
        </div>
      )}
    </div>
  );
}
