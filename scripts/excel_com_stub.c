/*
 * Minimal Excel.Application COM shim for the original LabVIEW 7.1 stands.
 *
 * LR2_1.exe opens its bundled XLS journal through Excel Automation before it
 * displays the measurement panel.  The experiment VM intentionally has no
 * licensed Microsoft Office installation.  This shim accepts the Automation
 * calls so the unmodified stand can run; the real journal is built separately
 * from the stand's saved observations and the supplied LR2_1.xls template.
 */
#define COBJMACROS
#include <windows.h>
#include <ole2.h>
#include <oleauto.h>

static LONG locks = 0;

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

typedef struct {
    IDispatch iface;
    LONG refs;
} ExcelStub;

typedef struct {
    IClassFactory iface;
    LONG refs;
} StubFactory;

static HRESULT STDMETHODCALLTYPE stub_query(IDispatch *self, REFIID riid, void **out) {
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
        result->bstrVal = SysAllocString(L"LR2_1.xls");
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

static ExcelStub *new_stub(void) {
    ExcelStub *obj = HeapAlloc(GetProcessHeap(), HEAP_ZERO_MEMORY, sizeof(*obj));
    if (!obj) return NULL;
    obj->iface.lpVtbl = &stub_vtable;
    obj->refs = 1;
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
    (void)self; (void)riid;
    log_call("CreateInstance", 0, 0);
    if (outer) return CLASS_E_NOAGGREGATION;
    if (!out) return E_POINTER;
    ExcelStub *obj = new_stub();
    if (!obj) return E_OUTOFMEMORY;
    *out = &obj->iface;
    return S_OK;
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
    (void)clsid; (void)riid;
    log_call("DllGetClassObject", 0, 0);
    return factory_query(&factory.iface, &IID_IClassFactory, out);
}

__declspec(dllexport) HRESULT WINAPI DllCanUnloadNow(void) {
    return locks == 0 ? S_OK : S_FALSE;
}
