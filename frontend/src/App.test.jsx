// @vitest-environment jsdom
import {afterEach,beforeEach,describe,it,expect,vi} from 'vitest';
import {render,screen,within,cleanup,waitFor,fireEvent} from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import App from './App';
import {api,send} from './api';
vi.mock('./api',()=>({api:vi.fn(),send:vi.fn(),download:vi.fn()}));
const routes=['Panel de control','Usuarios','Roles','Parámetros','Insumos','Productos','Proveedores','Planificación de producción','Fichas técnicas','Órdenes de producción','Almacenes de insumos: Ingresos','Almacenes de insumos: Salidas','Almacenes de insumos: Reportes gral. de ingreso','Almacenes de insumos: Reportes gral. de salida','Almacenes de producto terminado: Ingresos','Almacenes de producto terminado: Salidas','Almacenes de producto terminado: Reportes gral. de ingreso','Almacenes de producto terminado: Reportes gral. de salida','Ventas: Ventas','Clientes','Inventarios','Reportes: Ventas','Kardex insumos','Kardex producto terminado'];
beforeEach(()=>{sessionStorage.clear();vi.clearAllMocks();api.mockImplementation(async p=>{
if(p==='/auth/me')return {id:1,role:'administrador',username:'admin@gmail.com',permissions:['usuarios','almacen','ventas','ordenes']};
if(p==='/dashboard')return {};
if(p==='/users')return {users:[],roles:{}};
if(p==='/roles')return {administrador:['usuarios'],supervisor:['almacen']};
return [];
});send.mockResolvedValue({id:1});});
afterEach(cleanup);
async function login(){sessionStorage.setItem('textil-token','test');render(<App/>);await screen.findByText('admin@gmail.com');}
function nav(title){return within(screen.getByRole('navigation')).getByTitle(title);}
describe('Sistema-Himatex',()=>{
 it('navega por los 24 destinos del menú sin mezclar formularios',async()=>{
 await login();for(const title of routes){let el;if(title.includes(':'))el=nav(title);else el=within(screen.getByRole('navigation')).getByRole('button',{name:title,exact:true});await userEvent.click(el);expect(document.querySelector('main h1')).toBeTruthy();}
 });
 it('la categoría no solicita contacto y el proveedor sí',async()=>{
 await login();await userEvent.click(nav('Registros: Productos'));await userEvent.click(screen.getByTitle('Añadir Categoría'));expect(within(screen.getByRole('dialog')).queryByLabelText('Contacto (opcional)')).toBeNull();await userEvent.click(screen.getByRole('button',{name:'Cerrar',exact:true}));await userEvent.click(nav('Registros: Proveedores'));expect(screen.getByLabelText('Contacto (opcional)')).toBeTruthy();
 });
 it('separa salida no comercial de venta y exige motivo',async()=>{
 await login();await userEvent.click(nav('Almacenes de producto terminado: Salidas'));expect(screen.getByRole('heading',{name:'Salida de prendas · baja, donación u otro motivo'})).toBeTruthy();expect(screen.getByLabelText('Motivo de salida (baja, donación u otro)').required).toBe(true);expect(screen.queryByText('Preparar venta')).toBeNull();
 });
 it('el reporte filtra el almacén y dirección correctos',async()=>{
 await login();await userEvent.click(nav('Almacenes de insumos: Reportes gral. de ingreso'));api.mockResolvedValueOnce({rows:[],total_quantity:0,unit:'kg'});await userEvent.click(screen.getByRole('button',{name:'Consultar movimientos'}));await waitFor(()=>expect(api).toHaveBeenCalledWith('/reports/movements?warehouse=insumos&direction=ingreso'));
 });
});

const colorCatalog = [
 {id:1,kind:'categoria',name:'Ponchos',active:true},
 {id:2,kind:'fabricante',name:'Cruceña',active:true},
 {id:3,kind:'color',name:'8050 - Negro [F2]',color_code:'8050',color_name:'Negro',manufacturer_id:2,color_hex:null,active:true},
];
async function loginColors(){const previous=api.getMockImplementation();api.mockImplementation(p=>p==='/catalogs'?Promise.resolve(colorCatalog):previous(p));await login();}
it('filtra parámetros por tipo y muestra columnas específicas de color',async()=>{
 await loginColors();await userEvent.click(nav('Administración: Parámetros'));
 expect(screen.getByText('Ponchos')).toBeTruthy();expect(screen.queryByRole('columnheader',{name:'Código'})).toBeNull();
 await userEvent.click(screen.getByRole('button',{name:'Colores',exact:true}));
 expect(screen.getByRole('columnheader',{name:'Código'})).toBeTruthy();expect(screen.getByText('8050')).toBeTruthy();expect(screen.queryByText('Ponchos')).toBeNull();
 await userEvent.click(screen.getByRole('button',{name:'Fabricantes',exact:true}));expect(screen.queryByRole('columnheader',{name:'Código'})).toBeNull();expect(screen.getByText('Cruceña')).toBeTruthy();
});
it('permite guardar negro explícito al editar sin cambiar su referencia histórica',async()=>{
 await loginColors();await userEvent.click(nav('Administración: Parámetros'));await userEvent.click(screen.getByRole('button',{name:'Colores',exact:true}));await userEvent.click(screen.getByRole('button',{name:'Editar color'}));
 const dialog=within(screen.getByRole('dialog'));await userEvent.click(dialog.getByRole('button',{name:'Usar tono'}));expect(dialog.getByLabelText('Referencia visual HEX (opcional)').value).toBe('#000000');
 await userEvent.click(dialog.getByRole('button',{name:'Guardar'}));await waitFor(()=>expect(send).toHaveBeenCalledWith('/catalogs/3',expect.objectContaining({name:'8050 - Negro [F2]',color_hex:'#000000',manufacturer_id:2}),'PUT'));
});
it('sincroniza el selector de tono y permite quitar la referencia',async()=>{
 await loginColors();await userEvent.click(nav('Administración: Parámetros'));await userEvent.click(screen.getByRole('button',{name:'Colores',exact:true}));
 fireEvent.input(screen.getByLabelText('Elegir tono'),{target:{value:'#526b36'}});expect(screen.getByLabelText('Referencia visual HEX (opcional)').value).toBe('#526B36');await userEvent.click(screen.getByRole('button',{name:'Quitar referencia'}));expect(screen.getByLabelText('Referencia visual HEX (opcional)').value).toBe('');
});
