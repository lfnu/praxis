fn main() {
    // A macOS extension resolves Python symbols from the host interpreter.
    if std::env::var_os("CARGO_FEATURE_PYTHON").is_some()
        && std::env::var("CARGO_CFG_TARGET_OS").as_deref() == Ok("macos")
    {
        println!("cargo:rustc-cdylib-link-arg=-Wl,-undefined,dynamic_lookup");
        // ld otherwise stamps the absolute build directory into LC_ID_DYLIB.
        println!("cargo:rustc-cdylib-link-arg=-Wl,-install_name,@rpath/lib_praxis_engine.dylib");
    }
}
