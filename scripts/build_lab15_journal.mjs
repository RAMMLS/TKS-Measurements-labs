import fs from 'node:fs/promises';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
import {Workbook, SpreadsheetFile} from '@oai/artifact-tool';

const root=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'..');
const data=JSON.parse(await fs.readFile(path.join(root,'calculations/lab-1-5-results.json'),'utf8'));
const wb=Workbook.create();
const num=(sh,cell,value)=>{sh.getRange(cell).values=[[value]];};
const formula=(sh,cell,value)=>{sh.getRange(cell).formulas=[[value]];};

for (const x of data) {
  const sh=wb.worksheets.add(`Серия ${x.number}`);
  const stepStart=7;
  const stepEnd=stepStart+x.outlier_steps.length-1;
  const obsStart=43;
  const obsEnd=obsStart+x.observations.length-1;
  sh.showGridLines=false;
  sh.getRange('A1:L90').format.font={name:'Times New Roman',size:10,color:'#000000'};
  sh.getRange('A1:L90').format.verticalAlignment='center';
  sh.getRange('A1:L90').format.wrapText=true;
  sh.getRange('A:A').format.columnWidth=37;
  sh.getRange('B:B').format.columnWidth=18;
  sh.getRange('C:C').format.columnWidth=34;
  sh.getRange('D:D').format.columnWidth=3;
  sh.getRange('E:E').format.columnWidth=20;
  sh.getRange('F:F').format.columnWidth=18;
  sh.getRange('G:G').format.columnWidth=3;
  sh.getRange('H:H').format.columnWidth=32;
  sh.getRange('I:I').format.columnWidth=18;
  sh.getRange('J:J').format.columnWidth=3;
  sh.getRange('K:K').format.columnWidth=26;
  sh.getRange('L:L').format.columnWidth=22;
  sh.getRange('A1:C1').merge();
  num(sh,'A1',`Лабораторная работа № 1.5 — серия ${x.number}`);
  sh.getRange('A1:C1').format.font={name:'Arial',size:13,bold:true,color:'#173A7A'};
  sh.getRange('A1:C1').format.horizontalAlignment='center';
  sh.getRange('A2:C2').merge();
  num(sh,'A2',`Исходно n = ${x.initial_n}; уровень сигнала ≈ ${x.source_output_mv.toFixed(1).replace('.',',')} мВ; α = 0,05; P = 0,95`);
  sh.getRange('A2:C2').format.horizontalAlignment='center';
  sh.getRange('A4:C4').merge();num(sh,'A4','Проверка грубых погрешностей');
  sh.getRange('A4:C4').format.font={bold:true,color:'#173A7A'};
  sh.getRange('A4:C4').format.horizontalAlignment='center';
  sh.getRange('A5:C5').values=[['Проверяемый результат','Показание стенда','Решение']];
  const steps=[];
  for (const s of x.outlier_steps) {
    steps.push([
      s.side,
      `x̄=${s.mean.toFixed(4).replace('.',',')}; S=${s.sd.toFixed(4).replace('.',',')}; ν=${s.statistic.toFixed(4).replace('.',',')}; νкр=${s.critical.toFixed(4).replace('.',',')}`,
      s.excluded==='нет'?'ν < νкр, не исключать':`ν > νкр, исключить ${s.excluded}`,
    ]);
  }
  sh.getRange(`A${stepStart}:C${stepEnd}`).values=steps;
  sh.getRange(`A5:C${stepEnd}`).format.borders={preset:'all',style:'thin',color:'#808080'};
  sh.getRange(`A5:C${stepEnd}`).format.horizontalAlignment='center';
  sh.getRange('A5:C5').format.font={bold:true,color:'#FFFFFF'};
  sh.getRange('A5:C5').format.fill='#365F91';

  sh.getRange('A13:C13').merge();num(sh,'A13','Проверка нормальности по коэффициентам асимметрии и эксцесса');
  sh.getRange('A13:C13').format.font={bold:true,color:'#173A7A'};
  sh.getRange('A13:C13').format.horizontalAlignment='center';
  sh.getRange('A14:C20').values=[
    ['Показатель','Значение','Проверка'],
    ['Г₁',x.normality.g1,''],
    ['σГ₁',x.normality.sigma_g1,''],
    ['|Г₁| < 3σГ₁','', ''],
    ['Г₂',x.normality.g2,''],
    ['σГ₂',x.normality.sigma_g2,''],
    ['|Г₂| < 3σГ₂','', ''],
  ];
  formula(sh,'C17','=IF(ABS(B15)<3*B16,"выполнено","не выполнено")');
  formula(sh,'C20','=IF(ABS(B18)<3*B19,"выполнено","не выполнено")');
  sh.getRange('A14:C20').format.borders={preset:'all',style:'thin',color:'#808080'};
  sh.getRange('A14:C20').format.horizontalAlignment='center';
  sh.getRange('A14:C14').format.font={bold:true,color:'#FFFFFF'};
  sh.getRange('A14:C14').format.fill='#365F91';
  sh.getRange('B15:B19').setNumberFormat('0.0000');

  sh.getRange('A22:C22').merge();num(sh,'A22','Доверительные границы результата измерений');
  sh.getRange('A22:C22').format.font={bold:true,color:'#173A7A'};
  sh.getRange('A22:C22').format.horizontalAlignment='center';
  sh.getRange('A23:C33').values=[
    ['Величина','Значение','Примечание'],
    ['Число сохранённых наблюдений','','COUNT массива mass.dat'],
    ['Среднее арифметическое, мВ',x.final_mean_mv,'Показание стенда'],
    ['СКО ряда, мВ',x.final_sd_mv,'Показание стенда / округлённый экспорт'],
    ['Доверительная вероятность',0.95,'Принята для всех серий'],
    ['Квантиль Стьюдента',x.student_t,`ν = ${x.student_df}`],
    ['Случайная граница ε, мВ',x.random_bound_mv,'ε = t·S/√n'],
    ['Погрешность средства измерения, мВ',x.instrument_bound_mv,'0,04 + 0,0003·x̄'],
    ['Отношение θ/ε','','Для выбора правила объединения'],
    ['Итоговая граница Δ, мВ','','√(ε² + θ²)'],
    ['Результат измерения',x.result_full,'P = 0,95'],
  ];
  formula(sh,'B24',`=COUNT(F${obsStart}:F${obsEnd})`);
  formula(sh,'B31','=B30/B29');
  formula(sh,'B32','=SQRT(B29^2+B30^2)');
  sh.getRange('A23:C33').format.borders={preset:'all',style:'thin',color:'#808080'};
  sh.getRange('A23:C33').format.horizontalAlignment='center';
  sh.getRange('A23:C23').format.font={bold:true,color:'#FFFFFF'};
  sh.getRange('A23:C23').format.fill='#365F91';
  sh.getRange('B25:B32').setNumberFormat('0.0000');

  sh.getRange('E1:F1').merge();num(sh,'E1','Очищенный массив mass.dat');
  sh.getRange('E1:F1').format.font={bold:true,color:'#173A7A'};
  sh.getRange('E1:F1').format.horizontalAlignment='center';
  sh.getRange(`E42:F42`).values=[['№','U, мВ']];
  sh.getRange(`E${obsStart}:F${obsEnd}`).values=x.observations.map((value,index)=>[index+1,value]);
  sh.getRange(`E42:F${obsEnd}`).format.borders={preset:'all',style:'thin',color:'#999999'};
  sh.getRange(`E42:F42`).format.font={bold:true,color:'#FFFFFF'};
  sh.getRange(`E42:F42`).format.fill='#365F91';
  sh.getRange(`F${obsStart}:F${obsEnd}`).setNumberFormat('0.00');

  sh.getRange('H1:I1').merge();num(sh,'H1','Независимая проверка экспорта');
  sh.getRange('H1:I1').format.font={bold:true,color:'#173A7A'};
  sh.getRange('H1:I1').format.horizontalAlignment='center';
  sh.getRange('H3:I12').values=[
    ['Проверка','Результат'],
    ['n по mass.dat',''],
    ['Среднее по mass.dat, мВ',''],
    ['СКО по mass.dat, мВ',''],
    ['Г₁ по округлённому массиву',x.independent.moments_from_rounded_export.g1],
    ['Г₂ по округлённому массиву',x.independent.moments_from_rounded_export.g2],
    ['Нормальность по неравенствам',''],
    ['SHA-256 mass.dat',x.hash_sha256],
    ['Удалено стендом, значений',x.removed_count],
    ['Источник',x.mass_file],
  ];
  formula(sh,'I4',`=COUNT(F${obsStart}:F${obsEnd})`);
  formula(sh,'I5',`=AVERAGE(F${obsStart}:F${obsEnd})`);
  formula(sh,'I6',`=STDEV(F${obsStart}:F${obsEnd})`);
  formula(sh,'I9','=IF(AND(C17="выполнено",C20="выполнено"),"принято","отклонено")');
  sh.getRange('H3:I12').format.borders={preset:'all',style:'thin',color:'#999999'};
  sh.getRange('H3:I3').format.font={bold:true,color:'#FFFFFF'};
  sh.getRange('H3:I3').format.fill='#365F91';
  sh.getRange('I5:I8').setNumberFormat('0.000000');
  sh.getRange('I10:I10').format.font={name:'Menlo',size:8};
  sh.getRange('I10:I10').format.wrapText=true;

  sh.getRange('A35:C37').merge();
  num(sh,'A35','Примечание: stand-значения перенесены с экранов LR1_5.exe. mass.dat содержит массив, сохранённый штатной кнопкой стенда и округлённый до 0,01 мВ; небольшое отличие независимых статистик связано с этим округлением.');
  sh.getRange('A35:C37').format.font={italic:true,size:9};
  sh.getRange('A1:I70').format.rowHeight=20;
  for (const row of [1,2,4,13,22,35,36,37]) sh.getRange(`A${row}:I${row}`).format.rowHeight=28;
  for (let row=stepStart;row<=stepEnd;row++) sh.getRange(`A${row}:C${row}`).format.rowHeight=40;
  sh.getRange('H10:I10').format.rowHeight=62;
  sh.getRange('H12:I12').format.rowHeight=42;
  sh.freezePanes.freezeRows(4);
}

await wb.recalculate();
const checks=[];
for (const x of data) {
  const sh=wb.worksheets.getItem(`Серия ${x.number}`);
  const expected={B24:x.final_n,B31:x.ratio,B32:x.total_bound_mv};
  for (const [cell,value] of Object.entries(expected)) {
    const got=sh.getRange(cell).values[0][0];
    if (typeof got!=='number'||Math.abs(got-value)>0.00015) throw new Error(`Серия ${x.number}, ${cell}: ${got} != ${value}`);
    checks.push({series:x.number,cell,actual:got,expected:value});
  }
  if (sh.getRange('I9').values[0][0]!=='принято') throw new Error(`Серия ${x.number}: normality formula failed`);
}
await fs.writeFile(path.join(root,'validation/lab-1-5-journal-formula-check.json'),JSON.stringify(checks,null,2));
const inspect=await wb.inspect({kind:'region',sheetId:'Серия 1',range:'A1:I37',maxChars:8000,tableMaxRows:40,tableMaxCols:9});
await fs.writeFile(path.join(root,'validation/lab-1-5-journal-inspect.ndjson'),inspect.ndjson);
const out=await SpreadsheetFile.exportXlsx(wb);
await out.save(path.join(root,'report/Лабораторный журнал 1.5.xlsx'));
for (const x of data) {
  const preview=await wb.render({sheetName:`Серия ${x.number}`,range:'A1:I37',scale:1,format:'png'});
  await fs.writeFile(path.join(root,`validation/lab-1-5-journal-series-${x.number}.png`),new Uint8Array(await preview.arrayBuffer()));
  const observations=await wb.render({sheetName:`Серия ${x.number}`,range:`E42:F${42+x.final_n}`,scale:1,format:'png'});
  await fs.writeFile(path.join(root,`validation/lab-1-5-journal-observations-${x.number}.png`),new Uint8Array(await observations.arrayBuffer()));
}
console.log('Lab 1.5 journal exported and formulas checked.');
