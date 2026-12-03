"""Provider-independent CLI: install once, connect many local assistants."""
import argparse
import json
import os
from pathlib import Path
import shutil
import sys
from . import __version__
from .paths import config_dir
from .runtime import LocalClient, DaemonUnavailable, ensure_daemon, command_prefix, stop_daemon


def emit(value):
    print(json.dumps(value,ensure_ascii=False,indent=2))


def integration(client):
    executable=shutil.which('fatigueguard')
    prefix=[executable] if executable else command_prefix()
    command,*args=prefix
    args += ['mcp']
    entry={'command':command,'args':args}
    if client=='codex':
        return '[mcp_servers.fatigueguard]\ncommand = '+json.dumps(command)+'\nargs = '+json.dumps(args)+'\n'
    if client in ('copilot-cli','vscode'):
        entry={'type':'stdio',**entry,'tools':['*']}
    if client=='vscode-legacy':
        return {'servers':{'fatigueguard':{'type':'stdio',**entry}}}
    if client=='gemini-cli': entry['trust']=False
    return {'mcpServers':{'fatigueguard':entry}}


def main(argv=None):
    parser=argparse.ArgumentParser(prog='fatigueguard',description='Local preventive fatigue indicators / Indicadores preventivos locales. No camera starts without explicit local consent.')
    parser.add_argument('--version',action='version',version=__version__)
    parser.add_argument('--self-test',metavar='REPORT')
    sub=parser.add_subparsers(dest='command')
    desktop=sub.add_parser('desktop', help='Open local tray controls without a terminal')
    desktop.add_argument('--stop', action='store_true')
    daemon=sub.add_parser('daemon',help='Run shared local service (camera initially off)')
    daemon.add_argument('--background',action='store_true'); daemon.add_argument('--stop',action='store_true')
    for name in ('status','start','stop','calibrate','doctor','mcp'): sub.add_parser(name)
    config=sub.add_parser('configure')
    config.add_argument('--sensitivity',choices=['low','normal','high'])
    config.add_argument('--sound',choices=['on','off']);config.add_argument('--visual',choices=['on','off'])
    consent=sub.add_parser('consent',help='Local user authorization; never exposed as MCP/API grant')
    consent.add_argument('action',choices=['show','grant','revoke'])
    consent.add_argument('--camera',action='store_true');consent.add_argument('--share-status',action='store_true')
    consent.add_argument('--accept',action='store_true',help='Explicitly accept after reading camera/sharing implications; never implied by installation')
    configout=sub.add_parser('integration',help='Print config; does not overwrite client settings')
    configout.add_argument('client',choices=['claude-code','claude-desktop','codex','gemini-cli','copilot-cli','vscode','vscode-legacy'])
    startup=sub.add_parser('autostart',help='Optional idle daemon startup, never automatic camera activation')
    startup.add_argument('mode',choices=['enable','disable'])
    args=parser.parse_args(argv)
    try:
        if args.self_test:
            from .selftest import run
            return run(args.self_test)
        if args.command is None:
            parser.print_help(); return 0
        if args.command=='desktop':
            from .desktop import main as desktop_main
            return desktop_main(['--stop'] if args.stop else [])
        if args.command=='mcp':
            from .mcp_server import run
            run(); return 0
        if args.command=='integration':
            value=integration(args.client)
            print(value) if isinstance(value,str) else emit(value)
            return 0
        if args.command=='daemon':
            if args.stop:
                emit(stop_daemon())
            elif args.background:
                emit(ensure_daemon().request('GET','/v1/health'))
            else:
                from .api import run_daemon
                run_daemon()
            return 0
        if args.command=='consent':
            from .service import ConsentStore
            store=ConsentStore(config_dir())
            if args.action=='grant':
                if not (args.camera or args.share_status): raise ValueError('Select --camera and/or --share-status')
                notice='Camera: local live capture, no recording or images sent. Sharing: the AI host may send the coarse state to its cloud provider. / Cámara: captura local sin grabación. Compartir: la IA puede enviar el estado resumido a su proveedor.'
                print(notice,file=sys.stderr)
                if not args.accept:
                    if not sys.stdin.isatty() or input('Type YES / Escribí YES to authorize: ').strip()!='YES':
                        raise PermissionError('Consent was not granted')
                if args.camera: store.set_camera(True)
                if args.share_status: store.set_share_status(True)
            elif args.action=='revoke':
                store.revoke()
                try: LocalClient().request('POST','/v1/stop',{})
                except DaemonUnavailable: pass
            emit(store.get());return 0
        if args.command=='doctor':
            from .notifications import capabilities
            import importlib.util
            emit({'version':__version__,'camera_activated':False,'vision_installed':importlib.util.find_spec('mediapipe') is not None,
                  'mcp_installed':importlib.util.find_spec('mcp') is not None,'notifications':capabilities(),
                  'config_dir':str(config_dir()),'clients':{name:bool(shutil.which(name)) for name in ['claude','codex','gemini','copilot','code']},
                  'vendor_end_to_end_validation':'pending; SDK tests do not certify vendor apps'})
            return 0
        if args.command=='autostart':
            from .startup import set_enabled
            set_enabled(args.mode=='enable');emit({'autostart':args.mode=='enable','camera_on_startup':False});return 0
        client=ensure_daemon()
        if args.command=='status': emit(client.request('GET','/v1/status'))
        elif args.command=='configure':
            data={k:v for k,v in {'sensitivity':args.sensitivity,'sound':None if args.sound is None else args.sound=='on','visual':None if args.visual is None else args.visual=='on'}.items() if v is not None}
            emit(client.request('POST','/v1/configure',data))
        else: emit(client.request('POST','/v1/'+args.command,{}))
        return 0
    except (OSError,ValueError,RuntimeError) as error:
        print('FatigueGuard: '+str(error),file=sys.stderr)
        return 1


if __name__=='__main__': raise SystemExit(main())
