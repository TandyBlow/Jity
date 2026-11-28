/** N27 句内编辑层：把“屋里有X，A，B”写成“X A，B”。
 *  规则与 render_program.py 的 project_v3 一一对应，测试用同一份夹具。 */

const EXIST = /^[^，]{0,6}里有([^，。]+)(?:，(.+))?$/u;
const HEAD = /挂在|放在|戴在|扣在|系着|挡着|贴着|压在|斜挡|落在/u;
const DEIXIS = /^现(?=挂在|放在|戴在|扣在|系着|挡着|贴着|压在|斜挡|落在)/u;
const LOC = '上内里下外中';
const VERB_START = /^(?:挂在|挂|扣在|扣|系着|系|压在|压|贴着|贴|挡着|挡|放在|放|落在|落|抽|朝)/u;
const BARE = /无(?=[^，。]{1,4}(?:，|。|$))/gu;

function suffix(entity: string, attr: string): number {
  for (const n of [4, 3, 2]) {
    if (attr.length > n && attr.startsWith(entity.slice(-n))) return n;
  }
  return 0;
}

/** 返回改写后的子句；不是“屋里有”存在句时返回 null。 */
export function projectFact(text: string, names: string[]): string | null {
  const match = EXIST.exec(text.replace(/。$/u, ''));
  if (!match) return null;
  const entity = match[1];
  const attrs = (match[2] ?? '').split('，').filter(Boolean);
  if (!attrs.length) return null;
  const head = attrs.findIndex((attr) => HEAD.test(attr));
  const order = head >= 0
    ? [head, ...attrs.map((_, i) => i).filter((i) => i !== head)]
    : attrs.map((_, i) => i);
  const owner = entity.includes('的') ? entity.split('的')[0] : '';
  const tail = suffix(entity, attrs[0]);
  const rendered: string[] = [];
  order.forEach((idx, pos) => {
    const attr = attrs[idx].replace(DEIXIS, '');
    if (pos === 0) {
      if (head >= 0) {
        rendered.push(entity + attr.slice(suffix(entity, attr)));
      } else if (owner && names.includes(owner) && tail) {
        rendered.push(attr);
      } else if (attr.length >= 2 && attr[0] === entity.slice(-1) && LOC.includes(attr[1])) {
        rendered.push(entity + attr.slice(1));
      } else if (attr.length >= 3 && attr[1] === entity.slice(-1)) {
        rendered.push(entity + attr.slice(2));
      } else if (tail) {
        rendered.push(`${entity}，${attr.slice(tail)}`);
      } else {
        rendered.push(`${entity}，${attr}`);
      }
    } else {
      let rest = attr;
      for (const n of [4, 3, 2]) {
        if (attr.length > n && attr.startsWith(entity.slice(-n)) && VERB_START.test(attr.slice(n))) {
          rest = attr.slice(n);
          break;
        }
      }
      rendered.push(rest);
    }
  });
  return rendered.filter(Boolean).join('，').replace(/而非/gu, '，而不是').replace(BARE, '没有');
}
