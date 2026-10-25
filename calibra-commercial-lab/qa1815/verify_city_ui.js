// Run the actual 1.8.15 ranking function from the ZIP with isolated DOM doubles.
const fs=require('fs'),vm=require('vm'),child=require('child_process'),path=require('path');
const lab=path.resolve(__dirname,'..');
const archive=path.join(lab,'inputs','Calibra-Dashboard-1.8.15-City-Catalog-QA-Fixed.zip');
function unzip(filename){return child.execFileSync('unzip',['-p',archive,'k20-dashboard/'+filename],{encoding:'utf8'});}
const script=unzip('assets/js/admin.js');
const cityScript=unzip('assets/js/iran-cities.js');
const match=cityScript.match(/window\.K20IranCities\s*=\s*(\{.*?\});/s);
if(!match)throw Error('City catalog not readable');
const catalog=JSON.parse(match[1]);
const start=script.indexOf('  function renderCityBreakdown(row){'),end=script.indexOf('  function setupWpNoticeTray()');
if(start<0||end<start)throw Error('Actual ranking function not found');
const fnSource=script.slice(start,end);
function render(cities){
 const box={innerHTML:''},list={innerHTML:'',querySelectorAll:()=>[]},input={addEventListener:()=>{}};
 const elements={'k20d-city-breakdown':box,'k20d-city-list':list,'k20d-city-search':input};
 const ctx={document:{getElementById:id=>elements[id]||null},state:{regionalMetric:'revenue'},window:{K20IranCities:catalog},
  normalizeRegionText:x=>String(x||'').trim(),canonicalCitiesFor:code=>catalog[code],metricValue:(c,k)=>Number(c[k]||0),
  buildHeatScale:()=>({bands:[{color:'#fff',from:0,to:1}],fill:()=>'#fff'}),
  esc:String,num:String,metricFormat:String,money:String,rangeText:String,sectionRange:()=>0};
 vm.createContext(ctx);vm.runInContext(fnSource,ctx);
 ctx.renderCityBreakdown({code:'IR-01',name:'مرکزی',cities});
 return {box:box.innerHTML,list:list.innerHTML,rows:(list.innerHTML.match(/data-k20d-city=/g)||[]).length};
}
const tests=[];const chk=(name,pass,details)=>tests.push({name,pass,details});
let empty=render([]);
chk('no_order_no_rank_rows',empty.rows===0,{rows:empty.rows});
chk('no_order_shows_placeholder',empty.box.includes('سفارشی'),{placeholder:empty.box.slice(0,100)});
let one=render([{name:'غرق آباد',orders:1,revenue:1000,customers:1}]);
chk('one_order_one_rank_row',one.rows===1,{rows:one.rows});
chk('ordered_new_city_visible',one.list.includes('data-k20d-city="غرق آباد"'));
chk('zero_order_new_city_hidden',!one.list.includes('data-k20d-city="قورچی باشی"'));
let two=render([{name:'غرق آباد',orders:1,revenue:1000,customers:1},{name:'قورچی باشی',orders:2,revenue:2000,customers:1}]);
chk('two_order_cities_two_rank_rows',two.rows===2,{rows:two.rows});
chk('sorted_by_revenue',two.list.indexOf('data-k20d-city="قورچی باشی"')<two.list.indexOf('data-k20d-city="غرق آباد"'));
const report={source:'GitHub Actions Node VM real plugin ranking function',passed:tests.filter(x=>x.pass).length,failed:tests.filter(x=>!x.pass).length,checks:tests};
fs.mkdirSync(path.join(lab,'results'),{recursive:true});
fs.writeFileSync(path.join(lab,'results','city-ui.json'),JSON.stringify(report,null,2));
console.log(JSON.stringify(report,null,2));if(report.failed)process.exitCode=1;
