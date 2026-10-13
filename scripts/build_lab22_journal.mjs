import fs from 'node:fs/promises';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
import {Workbook, SpreadsheetFile} from '@oai/artifact-tool';

const root=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'..');
const data=JSON.parse(await fs.readFile(path.join(root,'calculations/lab-2-2-results.json'),'utf8'));
const wb=Workbook.create();
const value=(sh,cell,v)=>{sh.getRange(cell).values=[[v]];};
const formula=(sh,cell,v)=>{sh.getRange(cell).formulas=[[v]];};
const header=(sh,range)=>{
  sh.getRange(range).format.font={name:'Arial',size:9,bold:true,color:'#FFFFFF'};
  sh.getRange(range).format.fill='#365F91';
  sh.getRange(range).format.horizontalAlignment='center';
  sh.getRange(range).format.verticalAlignment='center';
};

function regimeSheet(regime,index){
  const name=index===0?'50 Гц, 10 В':'400 Гц, 3 В';
  const sh=wb.worksheets.add(name);
  sh.showGridLines=false;
  sh.getRange('A1:Q20').format.font={name:'Times New Roman',size:9,color:'#000000'};
  sh.getRange('A1:Q20').format.wrapText=true;
  sh.getRange('A1:Q20').format.verticalAlignment='center';
  sh.getRange('A1:Q1').merge();
  value(sh,'A1','Лабораторная работа № 2.2. Определение погрешности электронного вольтметра методом сличения');
  sh.getRange('A1:Q1').format.font={name:'Arial',size:14,bold:true,color:'#173A7A'};
  sh.getRange('A1:Q1').format.horizontalAlignment='center';
  sh.getRange('A2:Q2').merge();
  const referenceRange=Array.isArray(regime.reference_range_V)?'3 В (15 В только в точке 3,0 В)':`${regime.reference_range_V} В`;
  value(sh,'A2',`Частота ${regime.frequency_Hz} Гц; предел рабочего вольтметра ${regime.working_range_V} В; предел образцового вольтметра ${referenceRange}`);
  sh.getRange('A2:Q2').format.horizontalAlignment='center';
  sh.getRange('A4:Q5').values=[
    ['Uраб, В','Uобр, В','Uобр, В','Δ, В','Δ, В','δ, %','δ, %','Поправка, В','Поправка, В','Вариация, В','Вариация, %','Δдоп, В','δдоп, %','|Δ|/Δдоп','|Δ|/Δдоп','Погрешность','Вариация'],
    ['','возрастание','убывание','возрастание','убывание','возрастание','убывание','возрастание','убывание','','','','','возрастание','убывание','результат','результат'],
  ];
  header(sh,'A4:Q5');
  const start=6,end=15;
  sh.getRange(`A${start}:C${end}`).values=regime.rows.map(r=>[r.working_V,r.reference_ascending_V,r.reference_descending_V]);
  for(let row=start;row<=end;row++){
    formula(sh,`D${row}`,`=A${row}-B${row}`);
    formula(sh,`E${row}`,`=A${row}-C${row}`);
    formula(sh,`F${row}`,`=IF(B${row}=0,"",D${row}/B${row}*100)`);
    formula(sh,`G${row}`,`=IF(C${row}=0,"",E${row}/C${row}*100)`);
    formula(sh,`H${row}`,`=-D${row}`);
    formula(sh,`I${row}`,`=-E${row}`);
    formula(sh,`J${row}`,`=ABS(B${row}-C${row})`);
    formula(sh,`K${row}`,`=J${row}/A${row}*100`);
    formula(sh,`L${row}`,`=${regime.working_range_V}*2.5/100`);
    formula(sh,`M${row}`,`=L${row}/A${row}*100`);
    formula(sh,`N${row}`,`=ABS(D${row})/L${row}`);
    formula(sh,`O${row}`,`=ABS(E${row})/L${row}`);
    formula(sh,`P${row}`,`=IF(AND(ABS(D${row})<=L${row},ABS(E${row})<=L${row}),"годен","не годен")`);
    formula(sh,`Q${row}`,`=IF(J${row}<=L${row},"годен","не годен")`);
  }
  sh.getRange(`A4:Q${end}`).format.borders={preset:'all',style:'thin',color:'#888888'};
  sh.getRange(`A4:Q${end}`).format.horizontalAlignment='center';
  sh.getRange(`A${start}:E${end}`).setNumberFormat('0.0');
  sh.getRange(`F${start}:G${end}`).setNumberFormat('0.000');
  sh.getRange(`H${start}:J${end}`).setNumberFormat('0.000');
  sh.getRange(`K${start}:O${end}`).setNumberFormat('0.000');
  sh.getRange('A17:Q17').merge();
  const ef=regime.rows.reduce((n,r)=>n+(Math.abs(r.error_ascending_V)>r.allowable_abs_V)+(Math.abs(r.error_descending_V)>r.allowable_abs_V),0);
  const vf=regime.rows.filter(r=>!r.variation_pass).length;
  value(sh,'A17',`Итог режима: нарушений допуска погрешности — ${ef} из 20 направленных отсчётов; нарушений допуска вариации — ${vf} из 10 точек. Результат: НЕ ГОДЕН.`);
  sh.getRange('A17:Q17').format.font={bold:true,color:'#8B1A1A'};
  sh.getRange('A17:Q17').format.fill='#FDE9E7';
  sh.getRange('A17:Q17').format.horizontalAlignment='center';
  sh.getRange('A19:Q20').merge();
  value(sh,'A19','Формулы: Δ = Uраб − Uобр; δ = Δ/Uобр·100 %; поправка П = −Δ; b = |Uобр↑ − Uобр↓|; bδ = b/Uраб·100 %; Δдоп = 2,5 % от конечного значения установленного предела.');
  sh.getRange('A19:Q20').format.font={italic:true,size:9};
  for(const c of ['A','B','C']) sh.getRange(`${c}:${c}`).format.columnWidth=13;
  for(const c of ['D','E','F','G','H','I','J','K','L','M','N','O']) sh.getRange(`${c}:${c}`).format.columnWidth=14;
  sh.getRange('P:Q').format.columnWidth=16;
  sh.getRange('A1:Q20').format.rowHeight=22;
  sh.getRange('A1:Q2').format.rowHeight=34;
  sh.getRange('A4:Q5').format.rowHeight=42;
  sh.getRange('A17:Q17').format.rowHeight=44;
  sh.freezePanes.freezeRows(5);
  return sh;
}

data.regimes.forEach(regimeSheet);

{
  const sh=wb.worksheets.add('Итоги');
  sh.showGridLines=false;
  sh.getRange('A1:F22').format.font={name:'Times New Roman',size:11,color:'#000000'};
  sh.getRange('A1:F22').format.wrapText=true;
  sh.getRange('A1:F1').merge(); value(sh,'A1','Итоги лабораторной работы № 2.2');
  sh.getRange('A1:F1').format.font={name:'Arial',size:16,bold:true,color:'#173A7A'};
  sh.getRange('A1:F1').format.horizontalAlignment='center';
  sh.getRange('A3:F6').values=[
    ['Режим','Δдоп, В','Нарушения Δ','Нарушения b','Макс. |Δ|, В','Макс. b, В'],
    ['50 Гц; 10 В',0.25,5,1,1.0,0.8],
    ['400 Гц; 3 В',0.075,14,6,0.3,0.3],
    ['Всего','',data.summary.error_failures,data.summary.variation_failures,data.summary.worst_error_abs_V,data.summary.worst_variation_abs_V],
  ];
  header(sh,'A3:F3');
  sh.getRange('A3:F6').format.borders={preset:'all',style:'thin',color:'#777777'};
  sh.getRange('A3:F6').format.horizontalAlignment='center';
  sh.getRange('B4:F6').setNumberFormat('0.000');
  sh.getRange('A8:F12').merge();
  value(sh,'A8','Конкретный вывод: электронный вольтметр НЕ ГОДЕН. В режиме 50 Гц / 10 В максимальная погрешность равна 1,0 В при показании 7,0 В, что в 4 раза больше допуска 0,25 В; максимальная вариация 0,8 В также превышает допуск. В режиме 400 Гц / 3 В максимальная погрешность и вариация равны 0,3 В при допускаемых 0,075 В, то есть превышают предел в 4 раза.');
  sh.getRange('A8:F12').format.font={bold:true,color:'#8B1A1A',size:12};
  sh.getRange('A8:F12').format.fill='#FDE9E7';
  sh.getRange('A8:F12').format.verticalAlignment='center';
  sh.getRange('A14:F18').merge();
  value(sh,'A14','Образцовый электромагнитный вольтметр имеет класс 0,5, рабочий электронный — 2,5; по классу точности образцовое средство в 5 раз точнее. Оба прибора измеряют среднеквадратическое значение синусоидального переменного напряжения в диапазоне частот, включающем 50 и 400 Гц.');
  sh.getRange('A14:F18').format.font={italic:true};
  sh.getRange('A:A').format.columnWidth=27;
  for(const c of ['B','C','D','E','F']) sh.getRange(`${c}:${c}`).format.columnWidth=19;
  sh.getRange('A1:F22').format.rowHeight=24;
}

await wb.recalculate();
const checks=[];
for(const [sheet,cell,expected] of [
  ['50 Гц, 10 В','D12',1.0],
  ['50 Гц, 10 В','J12',0.8],
  ['400 Гц, 3 В','D7',0.1],
  ['400 Гц, 3 В','J7',0.3],
]){
  const got=wb.worksheets.getItem(sheet).getRange(cell).values[0][0];
  if(typeof got!=='number'||Math.abs(got-expected)>1e-9) throw new Error(`${sheet} ${cell}: ${got} != ${expected}`);
  checks.push({sheet,cell,actual:got,expected});
}
await fs.mkdir(path.join(root,'validation'),{recursive:true});
await fs.writeFile(path.join(root,'validation/lab-2-2-journal-formula-check.json'),JSON.stringify(checks,null,2));
const inspect=await wb.inspect({kind:'region',sheetId:'50 Гц, 10 В',range:'A1:Q20',maxChars:12000,tableMaxRows:25,tableMaxCols:18});
await fs.writeFile(path.join(root,'validation/lab-2-2-journal-inspect.ndjson'),inspect.ndjson);
const out=await SpreadsheetFile.exportXlsx(wb);
await out.save(path.join(root,'report/Лабораторный журнал 2.2.xlsx'));
for(const [sheet,file] of [['50 Гц, 10 В','lab-2-2-journal-50hz.png'],['400 Гц, 3 В','lab-2-2-journal-400hz.png'],['Итоги','lab-2-2-journal-summary.png']]){
  const p=await wb.render({sheetName:sheet,range:sheet==='Итоги'?'A1:F18':'A1:Q20',scale:1,format:'png'});
  await fs.writeFile(path.join(root,'validation',file),new Uint8Array(await p.arrayBuffer()));
}
console.log('Lab 2.2 journal exported and formulas checked.');
