install_data(
  'org.bakeryos.spotlight.desktop',
  install_dir: get_option('datadir') / 'applications',
)

desktop_utils = find_program('desktop-file-validate', required: false)
if desktop_utils.found()
  test(
    'Validate desktop file',
    desktop_utils,
    args: [meson.current_source_dir() / 'org.bakeryos.spotlight.desktop'],
  )
endif

install_data(
  'org.bakeryos.spotlight.metainfo.xml',
  install_dir: get_option('datadir') / 'metainfo',
)

appstreamcli = find_program('appstreamcli', required: false, disabler: true)
test(
  'Validate appstream file',
  appstreamcli,
  args: [
    'validate', '--no-net', '--explain',
    meson.current_source_dir() / 'org.bakeryos.spotlight.metainfo.xml',
  ],
)

systemd_user_dir = get_option('datadir') / 'systemd' / 'user'
service_conf = configuration_data()
service_conf.set('BINDIR', get_option('prefix') / get_option('bindir'))
configure_file(
  input: 'systemd/user/bakeryos-spotlight.service.in',
  output: 'bakeryos-spotlight.service',
  configuration: service_conf,
  install: true,
  install_dir: systemd_user_dir,
)
install_data(
  'systemd/user/bakeryos-spotlight.timer',
  install_dir: systemd_user_dir,
)

subdir('icons')
