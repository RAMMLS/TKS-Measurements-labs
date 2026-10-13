/*
 * Minimal Excel.Application COM shim for the original LabVIEW 7.1 stands.
 *
 * The LR2_x stands open their bundled XLS journals through Excel Automation before they
 * displays the measurement panel.  The experiment VM intentionally has no
 * licensed Microsoft Office installation.  This shim accepts the Automation
 * calls so the unmodified stand can run; the real journal is built separately
 * from the stand's saved observations and the supplied XLS template.
 */
#define COBJMACROS
#include <windows.h>
#include <ole2.h>
#include <oleauto.h>

static LONG locks = 0;
static void *application_vtable[414];

static void log_call(const char *kind, DISPID id, WORD flags) {
    char line[96];
    DWORD written;
    int length = wsprintfA(line, "%s id=0x%lx flags=0x%x\r\n", kind,
                           (unsigned long)id, (unsigned int)flags);
    HANDLE file = CreateFileA("C:\\excelstub.log", FILE_APPEND_DATA,
                              FILE_SHARE_READ | FILE_SHARE_WRITE, NULL,
                              OPEN_ALWAYS, FILE_ATTRIBUTE_NORMAL, NULL);
    if (file != INVALID_HANDLE_VALUE) {
        WriteFile(file, line, (DWORD)length, &written, NULL);
        CloseHandle(file);
    }
}

static void log_guid(const char *kind, REFIID iid) {
    char line[128];
    DWORD written;
    int length = wsprintfA(
        line,
        "%s {%08lx-%04x-%04x-%02x%02x-%02x%02x%02x%02x%02x%02x}\r\n",
        kind, (unsigned long)iid->Data1, iid->Data2, iid->Data3,
        iid->Data4[0], iid->Data4[1], iid->Data4[2], iid->Data4[3],
        iid->Data4[4], iid->Data4[5], iid->Data4[6], iid->Data4[7]);
    HANDLE file = CreateFileA("C:\\excelstub.log", FILE_APPEND_DATA,
                              FILE_SHARE_READ | FILE_SHARE_WRITE, NULL,
                              OPEN_ALWAYS, FILE_ATTRIBUTE_NORMAL, NULL);
    if (file != INVALID_HANDLE_VALUE) {
        WriteFile(file, line, (DWORD)length, &written, NULL);
        CloseHandle(file);
    }
}

static void log_return_probe(const char *kind, void *return_address) {
    unsigned char *p = (unsigned char *)return_address;
    char line[256];
    DWORD written;
    int length = wsprintfA(
        line,
        "%s ret=%p bytes=%02x %02x %02x %02x %02x %02x %02x %02x %02x %02x %02x %02x\r\n",
        kind, return_address, p[-12], p[-11], p[-10], p[-9], p[-8], p[-7],
        p[-6], p[-5], p[-4], p[-3], p[-2], p[-1]);
    HANDLE file = CreateFileA("C:\\excelstub.log", FILE_APPEND_DATA,
                              FILE_SHARE_READ | FILE_SHARE_WRITE, NULL,
                              OPEN_ALWAYS, FILE_ATTRIBUTE_NORMAL, NULL);
    if (file != INVALID_HANDLE_VALUE) {
        WriteFile(file, line, (DWORD)length, &written, NULL);
        CloseHandle(file);
    }
}

typedef struct {
    IDispatch iface;
    IRunnableObject runnable;
    LONG refs;
    IUnknown *marshaler;
} ExcelStub;

typedef struct {
    IClassFactory iface;
    LONG refs;
} StubFactory;

static HRESULT STDMETHODCALLTYPE stub_query(IDispatch *self, REFIID riid, void **out) {
    ExcelStub *obj = (ExcelStub *)self;
    log_guid("QueryInterface", riid);
    if (IsEqualIID(riid, &IID_IMarshal) && obj->marshaler)
        return IUnknown_QueryInterface(obj->marshaler, riid, out);
    if (IsEqualIID(riid, &IID_IRunnableObject)) {
        *out = &obj->runnable;
        IDispatch_AddRef(self);
        return S_OK;
    }
    if (!out) return E_POINTER;
    if (!IsEqualIID(riid, &IID_IUnknown) && !IsEqualIID(riid, &IID_IDispatch) &&
        !(riid->Data1 >= 0x00020800 && riid->Data1 <= 0x000209ff &&
          riid->Data2 == 0 && riid->Data3 == 0 &&
          riid->Data4[0] == 0xc0 && riid->Data4[7] == 0x46)) {
        *out = NULL;
        return E_NOINTERFACE;
    }
    *out = self;
    IDispatch_AddRef(self);
    return S_OK;
}

static ULONG STDMETHODCALLTYPE stub_addref(IDispatch *self) {
    ExcelStub *obj = (ExcelStub *)self;
    return (ULONG)InterlockedIncrement(&obj->refs);
}

static ULONG STDMETHODCALLTYPE stub_release(IDispatch *self) {
    ExcelStub *obj = (ExcelStub *)self;
    LONG value = InterlockedDecrement(&obj->refs);
    if (value == 0) {
        if (obj->marshaler) IUnknown_Release(obj->marshaler);
        InterlockedDecrement(&locks);
        HeapFree(GetProcessHeap(), 0, obj);
    }
    return (ULONG)value;
}

static HRESULT STDMETHODCALLTYPE stub_type_count(IDispatch *self, UINT *count) {
    (void)self;
    if (!count) return E_POINTER;
    *count = 0;
    return S_OK;
}

static HRESULT STDMETHODCALLTYPE stub_type_info(IDispatch *self, UINT index,
                                                 LCID lcid, ITypeInfo **info) {
    (void)self; (void)index; (void)lcid;
    if (!info) return E_POINTER;
    *info = NULL;
    return S_OK;
}

static HRESULT STDMETHODCALLTYPE stub_names(IDispatch *self, REFIID riid,
                                             LPOLESTR *names, UINT count,
                                             LCID lcid, DISPID *ids) {
    (void)self; (void)riid; (void)lcid;
    for (UINT i = 0; i < count; ++i) {
        if (!_wcsicmp(names[i], L"Workbooks")) ids[i] = 0x23c;
        else if (!_wcsicmp(names[i], L"Worksheets")) ids[i] = 0x1ee;
        else if (!_wcsicmp(names[i], L"Open")) ids[i] = 0x783;
        else if (!_wcsicmp(names[i], L"Item")) ids[i] = 0x0aa;
        else if (!_wcsicmp(names[i], L"Range")) ids[i] = 0x0c5;
        else if (!_wcsicmp(names[i], L"Value")) ids[i] = 0x006;
        else if (!_wcsicmp(names[i], L"Name")) ids[i] = 0x06e;
        else if (!_wcsicmp(names[i], L"Count")) ids[i] = 0x076;
        else ids[i] = 0x7000 + (DISPID)i;
    }
    return S_OK;
}

static HRESULT STDMETHODCALLTYPE stub_invoke(IDispatch *self, DISPID id,
                                              REFIID riid, LCID lcid, WORD flags,
                                              DISPPARAMS *params, VARIANT *result,
                                              EXCEPINFO *exception, UINT *arg_error) {
    (void)riid; (void)lcid; (void)params; (void)exception; (void)arg_error;
    log_call("Invoke", id, flags);
    if (!result || (flags & (DISPATCH_PROPERTYPUT | DISPATCH_PROPERTYPUTREF)))
        return S_OK;

    VariantInit(result);
    if (id == 0x06e) {
        result->vt = VT_BSTR;
        result->bstrVal = SysAllocString(L"LR2_2.xls");
    } else if (id == 0x076) {
        result->vt = VT_I4;
        result->lVal = 1;
    } else if (id == 0x22e || id == 0x157 || id == 0x131) {
        result->vt = VT_BOOL;
        result->boolVal = VARIANT_TRUE;
    } else {
        result->vt = VT_DISPATCH;
        result->pdispVal = self;
        IDispatch_AddRef(self);
    }
    return S_OK;
}

static IDispatchVtbl stub_vtable = {
    stub_query, stub_addref, stub_release, stub_type_count, stub_type_info,
    stub_names, stub_invoke
};

static HRESULT STDMETHODCALLTYPE app_get_workbooks(IDispatch *self,
                                                    IDispatch **out) {
    log_call("_Application.get_Workbooks", 0x23c, 0);
    if (!out) return E_POINTER;
    *out = self;
    IDispatch_AddRef(self);
    return S_OK;
}

static HRESULT STDMETHODCALLTYPE app_set_visible(IDispatch *self,
                                                  VARIANT_BOOL visible) {
    (void)self;
    log_call("_Application.set_Visible", 0x22e, (WORD)visible);
    return S_OK;
}

static HRESULT STDMETHODCALLTYPE probe_workbooks_open13(
    IDispatch *self, void *a1, void *a2, void *a3, void *a4, void *a5,
    void *a6, void *a7, void *a8, void *a9, void *a10, void *a11,
    void *a12, void *a13, void *a14) {
    (void)self; (void)a1; (void)a2; (void)a3; (void)a4; (void)a5;
    (void)a6; (void)a7; (void)a8; (void)a9; (void)a10; (void)a11;
    (void)a12; (void)a13; (void)a14;
    log_call("Workbooks._Open", 0x2aa, 0);
    log_return_probe("Probe", __builtin_return_address(0));
    return E_NOTIMPL;
}

static HRESULT STDMETHODCALLTYPE probe_workbooks_open15(
    IDispatch *self, void *a1, void *a2, void *a3, void *a4, void *a5,
    void *a6, void *a7, void *a8, void *a9, void *a10, void *a11,
    void *a12, void *a13, void *a14, void *a15, void *a16) {
    (void)self; (void)a1; (void)a2; (void)a3; (void)a4; (void)a5;
    (void)a6; (void)a7; (void)a8; (void)a9; (void)a10; (void)a11;
    (void)a12; (void)a13; (void)a14; (void)a15; (void)a16;
    log_call("Workbooks.Open", 0x783, 0);
    log_return_probe("Probe", __builtin_return_address(0));
    return E_NOTIMPL;
}

static void init_application_vtable(void) {
    static LONG initialized = 0;
    if (InterlockedCompareExchange(&initialized, 1, 0) != 0) return;
    for (unsigned i = 0; i < sizeof(application_vtable) / sizeof(*application_vtable); ++i)
        application_vtable[i] = (void *)probe_workbooks_open13;
    application_vtable[0] = (void *)stub_query;
    application_vtable[1] = (void *)stub_addref;
    application_vtable[2] = (void *)stub_release;
    application_vtable[3] = (void *)stub_type_count;
    application_vtable[4] = (void *)stub_type_info;
    application_vtable[5] = (void *)stub_names;
    application_vtable[6] = (void *)stub_invoke;
    application_vtable[15] = (void *)probe_workbooks_open13;
    application_vtable[19] = (void *)probe_workbooks_open15;
    application_vtable[52] = (void *)app_get_workbooks;
    application_vtable[283] = (void *)app_set_visible;
}

static ExcelStub *stub_from_runnable(IRunnableObject *self) {
    return CONTAINING_RECORD(self, ExcelStub, runnable);
}

static HRESULT STDMETHODCALLTYPE runnable_query(IRunnableObject *self,
                                                 REFIID riid, void **out) {
    return stub_query(&stub_from_runnable(self)->iface, riid, out);
}

static ULONG STDMETHODCALLTYPE runnable_addref(IRunnableObject *self) {
    return stub_addref(&stub_from_runnable(self)->iface);
}

static ULONG STDMETHODCALLTYPE runnable_release(IRunnableObject *self) {
    return stub_release(&stub_from_runnable(self)->iface);
}

static HRESULT STDMETHODCALLTYPE runnable_class(IRunnableObject *self,
                                                 CLSID *clsid) {
    (void)self;
    if (!clsid) return E_POINTER;
    clsid->Data1 = 0x00024500;
    clsid->Data2 = 0;
    clsid->Data3 = 0;
    clsid->Data4[0] = 0xc0;
    clsid->Data4[1] = 0;
    clsid->Data4[2] = 0;
    clsid->Data4[3] = 0;
    clsid->Data4[4] = 0;
    clsid->Data4[5] = 0;
    clsid->Data4[6] = 0;
    clsid->Data4[7] = 0x46;
    return S_OK;
}

static HRESULT STDMETHODCALLTYPE runnable_run(IRunnableObject *self,
                                               IBindCtx *context) {
    (void)self; (void)context;
    log_call("IRunnableObject.Run", 0, 0);
    return S_OK;
}

static BOOL STDMETHODCALLTYPE runnable_is_running(IRunnableObject *self) {
    (void)self;
    return TRUE;
}

static HRESULT STDMETHODCALLTYPE runnable_lock(IRunnableObject *self,
                                                BOOL lock, BOOL last_closes) {
    (void)self; (void)lock; (void)last_closes;
    return S_OK;
}

static HRESULT STDMETHODCALLTYPE runnable_contained(IRunnableObject *self,
                                                     BOOL contained) {
    (void)self; (void)contained;
    return S_OK;
}

static IRunnableObjectVtbl runnable_vtable = {
    runnable_query, runnable_addref, runnable_release, runnable_class,
    runnable_run, runnable_is_running, runnable_lock, runnable_contained
};

static ExcelStub *new_stub(void) {
    ExcelStub *obj = HeapAlloc(GetProcessHeap(), HEAP_ZERO_MEMORY, sizeof(*obj));
    if (!obj) return NULL;
    init_application_vtable();
    obj->iface.lpVtbl = (IDispatchVtbl *)application_vtable;
    obj->runnable.lpVtbl = &runnable_vtable;
    obj->refs = 1;
    if (FAILED(CoCreateFreeThreadedMarshaler((IUnknown *)&obj->iface,
                                             &obj->marshaler))) {
        HeapFree(GetProcessHeap(), 0, obj);
        return NULL;
    }
    InterlockedIncrement(&locks);
    return obj;
}

static HRESULT STDMETHODCALLTYPE factory_query(IClassFactory *self, REFIID riid,
                                                void **out) {
    if (!out) return E_POINTER;
    if (!IsEqualIID(riid, &IID_IUnknown) && !IsEqualIID(riid, &IID_IClassFactory)) {
        *out = NULL;
        return E_NOINTERFACE;
    }
    *out = self;
    IClassFactory_AddRef(self);
    return S_OK;
}

static ULONG STDMETHODCALLTYPE factory_addref(IClassFactory *self) {
    StubFactory *factory = (StubFactory *)self;
    return (ULONG)InterlockedIncrement(&factory->refs);
}

static ULONG STDMETHODCALLTYPE factory_release(IClassFactory *self) {
    StubFactory *factory = (StubFactory *)self;
    return (ULONG)InterlockedDecrement(&factory->refs);
}

static HRESULT STDMETHODCALLTYPE factory_create(IClassFactory *self,
                                                 IUnknown *outer, REFIID riid,
                                                 void **out) {
    (void)self;
    log_call("CreateInstance", 0, 0);
    log_guid("CreateInstance IID", riid);
    if (outer) return CLASS_E_NOAGGREGATION;
    if (!out) return E_POINTER;
    ExcelStub *obj = new_stub();
    if (!obj) return E_OUTOFMEMORY;
    HRESULT result = stub_query(&obj->iface, riid, out);
    stub_release(&obj->iface);
    return result;
}

static HRESULT STDMETHODCALLTYPE factory_lock(IClassFactory *self, BOOL lock) {
    (void)self;
    if (lock) InterlockedIncrement(&locks); else InterlockedDecrement(&locks);
    return S_OK;
}

static IClassFactoryVtbl factory_vtable = {
    factory_query, factory_addref, factory_release, factory_create, factory_lock
};

static StubFactory factory = {{&factory_vtable}, 1};

BOOL WINAPI DllMain(HINSTANCE instance, DWORD reason, LPVOID reserved) {
    (void)instance; (void)reason; (void)reserved;
    return TRUE;
}

__declspec(dllexport) HRESULT WINAPI DllGetClassObject(REFCLSID clsid,
                                                       REFIID riid, void **out) {
    (void)clsid;
    log_call("DllGetClassObject", 0, 0);
    log_guid("DllGetClassObject IID", riid);
    return factory_query(&factory.iface, riid, out);
}

__declspec(dllexport) HRESULT WINAPI DllCanUnloadNow(void) {
    return locks == 0 ? S_OK : S_FALSE;
}
