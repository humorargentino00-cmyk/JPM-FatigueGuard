"""Real official SDK stdio/API smoke against an installed CLI or frozen binary."""
import argparse
import asyncio
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
from mcp import Client, StdioServerParameters


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--executable',required=True)
    parser.add_argument('--report',required=True)
    args=parser.parse_args()
    executable=str(Path(args.executable).resolve())
    report={'webcam_tested':False,'vendor_host_tested':False,'checks':[]}
    with tempfile.TemporaryDirectory(prefix='fatigueguard-smoke-') as folder:
        env=os.environ.copy();env['FATIGUEGUARD_HOME']=folder
        def run_cli(*argv,expected=0):
            result=subprocess.run([executable,*argv],env=env,capture_output=True,text=True,timeout=35)
            if result.returncode!=expected:
                raise AssertionError(f'CLI {argv[0]} failed: {result.stderr[-1500:]}')
            return json.loads(result.stdout)
        try:
            initial=run_cli('status')
            assert not initial['camera_consent'] and not initial['share_status_consent'] and not initial['monitoring']
            report['checks'].append({'name':'idle_daemon_private_api','passed':True})
            denied=subprocess.run([executable,'start'],env=env,capture_output=True,text=True,timeout=20)
            assert denied.returncode!=0
            assert not run_cli('status')['monitoring']
            report['checks'].append({'name':'camera_denied_without_consent','passed':True})
            async def exercise(mode):
                parameters=StdioServerParameters(command=executable,args=['mcp'],env={'FATIGUEGUARD_HOME':folder})
                async with Client(parameters,mode=mode,read_timeout_seconds=30) as client:
                    listed=await client.list_tools()
                    assert len(listed.tools)==6
                    assert not any('grant' in t.name for t in listed.tools)
                    result=await client.call_tool('fatigueguard_status')
                    assert result.structured_content['sharing_allowed'] is False and 'state' not in result.structured_content
                    denied=await client.call_tool('fatigueguard_start')
                    assert denied.is_error
                    # Explicit local summary consent only. Never grant camera in this smoke.
                    run_cli('consent','grant','--share-status','--accept')
                    result=await client.call_tool('fatigueguard_status')
                    assert result.structured_content['state']=='Sin señal fiable'
                    denied=await client.call_tool('fatigueguard_start')
                    assert denied.is_error
                    changed=await client.call_tool('fatigueguard_configure',{'sensitivity':'high','sound':False,'visual':True})
                    assert not changed.is_error
                    stopped=await client.call_tool('fatigueguard_stop')
                    assert not stopped.is_error
                    await client.call_tool('fatigueguard_revoke')
                    private=await client.call_tool('fatigueguard_status')
                    assert private.structured_content['sharing_allowed'] is False
                report['checks'].append({'name':'official_sdk_stdio_'+mode,'passed':True})
            asyncio.run(exercise('auto'))
            asyncio.run(exercise('legacy'))
            assert not run_cli('status')['monitoring']
            assert not run_cli('status')['camera_consent']
            run_cli('daemon','--stop')
            runtime=Path(folder)/'runtime.json'
            for _ in range(100):
                if not runtime.exists(): break
                time.sleep(.05)
            assert not runtime.exists()
            report['checks'].append({'name':'daemon_shutdown_cleanup','passed':True})
            report['passed']=True
        except Exception as error:
            report['passed']=False;report['error']=str(error)
            try: run_cli('daemon','--stop')
            except Exception: pass
        finally:
            target=Path(args.report).resolve();target.parent.mkdir(parents=True,exist_ok=True)
            target.write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(report))
    return 0 if report['passed'] else 1


if __name__=='__main__': raise SystemExit(main())
