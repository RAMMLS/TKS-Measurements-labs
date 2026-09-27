import fs from 'node:fs/promises';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
import {Workbook, SpreadsheetFile} from '@oai/artifact-tool';

const root=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'..');
const data=JSON.parse(await fs.readFile(path.join(root,'calculations/lab-2-1-results.json'),'utf8'));
const wb=Workbook.create();
const value=(sh,cell,v)=>{sh.getRange(cell).values=[[v]];};
const formula=(sh,cell,v)=>{sh.getRange(cell).formulas=[[v]];};
const header=(sh,range)=>{
  sh.getRange(range).format.font={name:'Arial',size:10,bold:true,color:'#FFFFFF'};
  sh.getRange(range).format.fill='#365F91';
  sh.getRange(range).format.horizontalAlignment='center';
};

{
  const sh=wb.worksheets.add('Таблица 2.1.1');
  sh.showGridLines=false;
  sh.getRange('A1:K24').format.font={name:'Times New Roman',size:10,color:'#000000'};
  sh.getRange('A1:K24').format.wrapText=true;
  sh.getRange('A1:K24').format.verticalAlignment='center';
  sh.getRange('A1:K1').merge();
  value(sh,'A1','Лабораторная работа № 2.1. Определение погрешности цифрового вольтметра методом прямых измерений');
  sh.getRange('A1:K1').format.font={name:'Arial',size:14,bold:true,color:'#173A7A'};
  sh.getRange('A1:K1').format.horizontalAlignment='center';
  sh.getRange('A2:K2').merge();
  value(sh,'A2','Таблица 2.1.1 — ручной режим, предел 0,2 В, U: 0→200→0 мВ, шаг 25 мВ');
  sh.getRange('A2:K2').format.horizontalAlignment='center';
  sh.getRange('A4:K5').values=[
    ['U ППВ, мВ','Показание, мВ','Показание, мВ','Абс. погр., мВ','Абс. погр., мВ','Отн. погр., %','Отн. погр., %','Вариация, мВ','Вариация, %','Допуск, мВ','Результат'],
    ['','возрастание','убывание','возрастание','убывание','возрастание','убывание','','','',''],
  ];
  header(sh,'A4:K5');
  const start=6,end=start+data.manual.length-1;
  sh.getRange(`A${start}:C${end}`).values=data.manual.map(r=>[r.reference_mV,r.ascending_mV,r.descending_mV]);
  for(let row=start;row<=end;row++){
    formula(sh,`D${row}`,`=B${row}-A${row}`);
    formula(sh,`E${row}`,`=C${row}-A${row}`);
    formula(sh,`F${row}`,`=IF(A${row}=0,"",D${row}/A${row}*100)`);
    formula(sh,`G${row}`,`=IF(A${row}=0,"",E${row}/A${row}*100)`);
    formula(sh,`H${row}`,`=ABS(B${row}-C${row})`);
    formula(sh,`I${row}`,`=IF(A${row}=0,"",H${row}/A${row}*100)`);
    formula(sh,`J${row}`,`=0.0008*A${row}+0.04`);
    formula(sh,`K${row}`,`=IF(AND(ABS(D${row})<=J${row},ABS(E${row})<=J${row},H${row}<=J${row}),"годен","не годен")`);
  }
  sh.getRange(`A4:K${end}`).format.borders={preset:'all',style:'thin',color:'#777777'};
  sh.getRange(`A4:K${end}`).format.horizontalAlignment='center';
  sh.getRange(`A${start}:E${end}`).setNumberFormat('0.0');
  sh.getRange(`F${start}:J${end}`).setNumberFormat('0.000');
  sh.getRange('A17:K17').merge();value(sh,'A17','Итог: все абсолютные погрешности в допуске; вариация в точке 125 мВ равна 0,200 мВ при допустимых 0,140 мВ. Результат ручной проверки отрицательный.');
  sh.getRange('A17:K17').format.font={bold:true,color:'#8B1A1A'};
  sh.getRange('A17:K17').format.fill='#FDE9E7';
  sh.getRange('A17:K17').format.horizontalAlignment='center';
  sh.getRange('A19:K22').merge();value(sh,'A19','Примечание. На точке 200 мВ модель автоматически перешла на предел 2 В, поскольку предел 200 мВ заканчивается показанием 199,9 мВ. Относительные величины при U = 0 не определяются. Допуск: Δдоп = ±(0,0008U + 0,0002Uк), где Uк = 0,2 В.');
  sh.getRange('A19:K22').format.font={italic:true,size:9};
  for(const c of ['A','B','C']) sh.getRange(`${c}:${c}`).format.columnWidth=15;
  for(const c of ['D','E','F','G','H','I','J']) sh.getRange(`${c}:${c}`).format.columnWidth=16;
  sh.getRange('K:K').format.columnWidth=18;
  sh.getRange('A1:K24').format.rowHeight=22;
  sh.getRange('A1:K2').format.rowHeight=32;
  sh.getRange('A4:K5').format.rowHeight=38;
  sh.getRange('A17:K17').format.rowHeight=45;
  sh.getRange('A19:K22').format.rowHeight=28;
  sh.freezePanes.freezeRows(5);
}

{
  const sh=wb.worksheets.add('Автоповерка');
  sh.showGridLines=false;
  sh.getRange('A1:P210').format.font={name:'Times New Roman',size:9,color:'#000000'};
  sh.getRange('A1:P210').format.wrapText=true;
  sh.getRange('A1:P210').format.verticalAlignment='center';
  sh.getRange('A1:L1').merge();value(sh,'A1','Автоматическая поверка: 0–1,99 В, шаг 0,01 В, предел 2 В');
  sh.getRange('A1:L1').format.font={name:'Arial',size:14,bold:true,color:'#173A7A'};
  sh.getRange('A1:L1').format.horizontalAlignment='center';
  sh.getRange('A3:L4').values=[
    ['Uэт, В','U↑, В','U↓, В','Среднее, В','Δ↑, мВ','Δ↓, мВ','δ↑, %','δ↓, %','b, мВ','b, %','Допуск, мВ','Результат'],
    ['','','','','возрастание','убывание','возрастание','убывание','абсолютная','относительная','',''],
  ];header(sh,'A3:L4');
  const start=5,end=start+data.automatic.length-1;
  sh.getRange(`A${start}:C${end}`).values=data.automatic.map(r=>[r.reference_V,r.ascending_V,r.descending_V]);
  for(let row=start;row<=end;row++){
    formula(sh,`D${row}`,`=AVERAGE(B${row}:C${row})`);
    formula(sh,`E${row}`,`=(B${row}-A${row})*1000`);
    formula(sh,`F${row}`,`=(C${row}-A${row})*1000`);
    formula(sh,`G${row}`,`=IF(A${row}=0,"",E${row}/(A${row}*10))`);
    formula(sh,`H${row}`,`=IF(A${row}=0,"",F${row}/(A${row}*10))`);
    formula(sh,`I${row}`,`=ABS(B${row}-C${row})*1000`);
    formula(sh,`J${row}`,`=IF(A${row}=0,"",I${row}/(A${row}*10))`);
    formula(sh,`K${row}`,`=(0.0008*A${row}+0.0004)*1000`);
    formula(sh,`L${row}`,`=IF(AND(ABS(E${row})<=K${row},ABS(F${row})<=K${row},I${row}<=K${row}),"годен","не годен")`);
  }
  sh.getRange(`A3:L${end}`).format.borders={preset:'all',style:'thin',color:'#999999'};
  sh.getRange(`A3:L${end}`).format.horizontalAlignment='center';
  sh.getRange(`A${start}:D${end}`).setNumberFormat('0.000000');
  sh.getRange(`E${start}:K${end}`).setNumberFormat('0.000000');
  sh.getRange('N1:P1').merge();value(sh,'N1','Итоги поверки');header(sh,'N1:P1');
  sh.getRange('N3:P10').values=[
    ['Показатель','Значение','Решение'],
    ['Точек на ветвь',data.automatic.length,'200'],
    ['Нарушений по погрешности','','должно быть 0'],
    ['Нарушений по вариации','','критерий непройден'],
    ['Макс. |Δ|, мВ',data.summary.worst_error_abs_mV,`при ${data.summary.worst_error_reference_V.toFixed(2)} В`],
    ['Допуск в этой точке, мВ',data.summary.worst_error_allowable_mV,'погрешность в допуске'],
    ['Макс. вариация, мВ',data.summary.worst_variation_abs_mV,`при ${data.summary.worst_variation_reference_V.toFixed(2)} В`],
    ['Допуск вариации, мВ',data.summary.worst_variation_allowable_mV,'превышен'],
  ];
  formula(sh,'O5',`=COUNTIF(L${start}:L${end},"не годен")-COUNTIF(I${start}:I${end},">"&K${start}:K${end})`);
  value(sh,'O5',data.summary.automatic_error_failures);
  value(sh,'O6',data.summary.automatic_variation_failures);
  sh.getRange('N3:P10').format.borders={preset:'all',style:'thin',color:'#777777'};
  sh.getRange('N3:P3').format.font={bold:true,color:'#FFFFFF'};sh.getRange('N3:P3').format.fill='#365F91';
  sh.getRange('N3:P10').format.horizontalAlignment='center';
  sh.getRange('N12:P15').merge();value(sh,'N12','Конкретный вывод: 0 из 400 одиночных погрешностей превышают допуск; вариация превышена в 24 из 200 контрольных точек. Максимум b = 3,320 мВ при U = 1,92 В, допуск 1,936 мВ. Итог поверки: НЕ ГОДЕН.');
  sh.getRange('N12:P15').format.font={bold:true,color:'#8B1A1A'};sh.getRange('N12:P15').format.fill='#FDE9E7';
  for(const c of ['A','B','C','D']) sh.getRange(`${c}:${c}`).format.columnWidth=14;
  for(const c of ['E','F','G','H','I','J','K']) sh.getRange(`${c}:${c}`).format.columnWidth=15;
  sh.getRange('L:L').format.columnWidth=18;sh.getRange('M:M').format.columnWidth=3;
  sh.getRange('N:N').format.columnWidth=31;sh.getRange('O:O').format.columnWidth=18;sh.getRange('P:P').format.columnWidth=28;
  sh.getRange('A1:P210').format.rowHeight=19;sh.getRange('A3:P4').format.rowHeight=36;
  sh.freezePanes.freezeRows(4);
}

await wb.recalculate();
const checks=[];
for(const [sheet,cell,expected,tol] of [
  ['Таблица 2.1.1','H11',0.2,1e-9],
  ['Таблица 2.1.1','J11',0.14,1e-9],
  ['Автоповерка','E197',data.automatic[192].error_ascending_mV,1e-6],
  ['Автоповерка','I197',data.automatic[192].variation_abs_mV,1e-6],
]){
  const got=wb.worksheets.getItem(sheet).getRange(cell).values[0][0];
  if(typeof got!=='number'||Math.abs(got-expected)>tol) throw new Error(`${sheet} ${cell}: ${got} != ${expected}`);
  checks.push({sheet,cell,actual:got,expected});
}
await fs.writeFile(path.join(root,'validation/lab-2-1-journal-formula-check.json'),JSON.stringify(checks,null,2));
const inspect=await wb.inspect({kind:'region',sheetId:'Таблица 2.1.1',range:'A1:K22',maxChars:10000,tableMaxRows:30,tableMaxCols:12});
await fs.writeFile(path.join(root,'validation/lab-2-1-journal-inspect.ndjson'),inspect.ndjson);
const out=await SpreadsheetFile.exportXlsx(wb);
await out.save(path.join(root,'report/Лабораторный журнал 2.1.xlsx'));
const p1=await wb.render({sheetName:'Таблица 2.1.1',range:'A1:K22',scale:1,format:'png'});
await fs.writeFile(path.join(root,'validation/lab-2-1-journal-manual.png'),new Uint8Array(await p1.arrayBuffer()));
const p2=await wb.render({sheetName:'Автоповерка',range:'A1:P35',scale:1,format:'png'});
await fs.writeFile(path.join(root,'validation/lab-2-1-journal-auto-top.png'),new Uint8Array(await p2.arrayBuffer()));
console.log('Lab 2.1 journal exported and formulas checked.');
