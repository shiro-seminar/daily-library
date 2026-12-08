const {test}=require('node:test');
const assert=require('node:assert/strict');
const {matches}=require('../assets/archive.js');
const entry={id:31,title:'ローマの海洋コンクリート',field:'材料科学',category:'科学・技術',keywords:['ポゾラン'],text:'内部に鉱物が形成される',available:true};
test('Japanese fulltext and fullwidth lecture number search',()=>{
  assert.ok(matches(entry,'第３１回 ポゾラン','',''));
  assert.ok(matches(entry,'鉱物','',''));
  assert.equal(matches(entry,'国際法','',''),false);
});
test('combined domain and availability filters',()=>{
  assert.ok(matches(entry,'','科学・技術','available'));
  assert.equal(matches(entry,'','社会・歴史','available'),false);
  assert.equal(matches(entry,'','','index'),false);
});
