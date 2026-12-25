// A page of KDE's Settings that shows one of Vatayana's own windows inside itself.
// The window is the app's, in Python: /usr/share/vatayana/vatayana_settings.py puts it there. make.sh builds one such file for each page.
#define PY_SSIZE_T_CLEAN
#include <Python.h>
#include <KCModule>
#include <KPluginFactory>
#include <QWidget>
#include <dlfcn.h>

static void ask(const char *function, const char *app, QWidget *place)
{
    if (!Py_IsInitialized()) {      // the first of the pages starts Python, and it stays
        Dl_info python;             // Python's own parts look for it among what every part of a program can see
        if (dladdr((void *)&Py_IsInitialized, &python)) {
            dlopen(python.dli_fname, RTLD_NOW | RTLD_GLOBAL);
        }
        PyConfig config;
        PyConfig_InitIsolatedConfig(&config);
        config.write_bytecode = 0;
        PyConfig_SetBytesString(&config, &config.program_name, "/usr/bin/python3");
        const PyStatus status = Py_InitializeFromConfig(&config);
        PyConfig_Clear(&config);
        if (PyStatus_Exception(status)) {
            return;
        }
        PyRun_SimpleString("import sys; sys.path.insert(0, '/usr/share/vatayana')");
        PyEval_SaveThread();
    }
    const PyGILState_STATE state = PyGILState_Ensure();
    PyObject *module = PyImport_ImportModule("vatayana_settings");
    PyObject *result = module ? PyObject_CallMethod(module, function, "sK", app, (unsigned long long)(quintptr)place) : nullptr;
    if (!result) {
        PyErr_Print();
    }
    Py_XDECREF(result);
    Py_XDECREF(module);
    PyGILState_Release(state);
}

class Page : public KCModule
{
    Q_OBJECT
public:
    Page(QObject *parent, const KPluginMetaData &data)
        : KCModule(parent, data)
    {
        setButtons(NoAdditionalButton);
        ask("enter", APP, widget());
    }
    ~Page() override
    {
        ask("leave", APP, widget());
    }
};

K_PLUGIN_CLASS_WITH_JSON(Page, "page.json")

#include "page.moc"
