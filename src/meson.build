py.install_sources(
  [
    'bakeryos_spotlight/__init__.py',
    'bakeryos_spotlight/__main__.py',
    'bakeryos_spotlight/config.py',
    'bakeryos_spotlight/library.py',
    'bakeryos_spotlight/main.py',
    'bakeryos_spotlight/rotation.py',
    'bakeryos_spotlight/wallpaper.py',
    'bakeryos_spotlight/window.py',
  ],
  subdir: 'bakeryos_spotlight',
  preserve_path: false,
)

launcher_conf = configuration_data()
launcher_conf.set('PYTHON', py.full_path())
launcher_conf.set('MODULEDIR', py.get_install_dir())

configure_file(
  input: 'bakeryos-spotlight.in',
  output: 'bakeryos-spotlight',
  configuration: launcher_conf,
  install: true,
  install_dir: get_option('bindir'),
  install_mode: 'rwxr-xr-x',
)
