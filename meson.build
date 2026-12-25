project(
  'bakeryos-spotlight-wallpaper',
  version: '0.1.0',
  meson_version: '>= 1.0.0',
  license: 'GPL-3.0-or-later',
)

python = import('python')
py = python.find_installation('python3')
gnome = import('gnome')

subdir('src')
subdir('data')

test(
  'bakeryos-spotlight-unit',
  py,
  args: [
    '-m', 'unittest', 'discover',
    '-s', meson.project_source_root() / 'tests',
  ],
  env: {'PYTHONPATH': meson.project_source_root() / 'src'},
  timeout: 60,
)

gnome.post_install(
  gtk_update_icon_cache: true,
  update_desktop_database: true,
)
