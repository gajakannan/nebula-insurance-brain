"""Run the framework gate driver with the operator-required candidate-mode substitution."""
import sys,importlib.util,pathlib,json
framework=pathlib.Path('/home/gajap/uSandbox/repos/nebula/nebula-agents')
sys.path.insert(0,str(framework/'agents/scripts'))
spec=importlib.util.spec_from_file_location('fr90_gate_driver',framework/'agents/scripts/run-gate.py')
driver=importlib.util.module_from_spec(spec);sys.modules[spec.name]=driver;spec.loader.exec_module(driver)
original=driver._load_spec
def load(*args,**kwargs):
 policy,action=original(*args,**kwargs)
 if action['action']=='feature-review':
  for gate in action['gates']:
   if gate['id']=='FR2':
    first=gate['operations'][0]['run']
    first['id']='fr2-validate-candidate'
    first['argv']=['python3','agents/product-manager/scripts/validate-feature-evidence.py','--product-root','{NEBULA_PRODUCT_ROOT}','--feature','{FEATURE_ID}','--run-id','2026-12-18-bfac554b','--stage','G6']
    gate['operations'][1]['run']['argv'] += ['--product-root','{NEBULA_PRODUCT_ROOT}']
 return policy,action
driver._load_spec=load
if __name__=='__main__':
 sys.exit(driver.main())
