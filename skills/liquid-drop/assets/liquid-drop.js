// Attach a lens to a local section. The browser samples its live content, including text.
export function mountLiquidDrop(host, { radius = 90, autoplay = true } = {}) {
  if (!(host instanceof HTMLElement)) throw new TypeError('Liquid Drop 需要一个 HTML 容器');
  if (!Number.isFinite(radius) || radius <= 0) throw new RangeError('radius 必须是正数');
  const prefix = 'liquid-drop-' + Math.random().toString(36).slice(2);
  const ns = 'http://www.w3.org/2000/svg';
  function node(tag, parent, attrs) {
    const el = document.createElementNS(ns, tag);
    for (const [key, value] of Object.entries(attrs)) el.setAttribute(key, value);
    if (parent) parent.appendChild(el);
    return el;
  }

  // Generate displacement (red/green) and specular maps once. Only their bounds move.
  const side = 384;
  const canvas = document.createElement('canvas');
  canvas.width = canvas.height = side;
  const ctx = canvas.getContext('2d');
  const field = ctx.createImageData(side, side);
  const gloss = ctx.createImageData(side, side);
  const bell = v => Math.exp(-v*v);
  for (let j=0; j<side; j++) {
    for (let i=0; i<side; i++) {
      const u = ((i+.5)/side-.5)*2.6, v = ((j+.5)/side-.5)*2.6;
      const r = Math.hypot(u, v), k = (j*side+i)*4;
      const bend = .31 + .38*r**6 + .29*r**18;
      field.data[k] = 127.5*(1-u*bend);
      field.data[k+1] = 127.5*(1-v*bend);
      field.data[k+3] = 255*Math.min(1, (1-r)*side/2.6);
      const top = (-.54*u-.84*v)/r, bottom = Math.max(0,-top);
      const a = .84*u-.54*v, b = top*r;
      const shade = r>1 ? (.14+.31*bottom)*bell((r-1.04)/.124) : .65*bell((r-.938)/.044);
      const light = .68*bell((r-.987)/.018)*(.5+.5*Math.abs(top))
        + .68*bell((r-.86)/.034)*bottom**7 + .24*bell((r-.75)/.14)*bottom**4
        + .5*bell((r-.89)/.036)*Math.max(0,top)**6
        + .98*bell(a/.224)*bell((b-.753+.75*a*a)/.056)
        + .96*bell((a+.3)/.06)*bell((b-.69)/.04);
      const alpha = light+shade*(1-light);
      const bright = Math.min(1, light / Math.max(.001,alpha));
      gloss.data[k] = 246*bright;
      gloss.data[k+1] = 18+237*bright;
      gloss.data[k+2] = 46+209*bright;
      gloss.data[k+3] = 255*alpha;
    }
  }

  const svg = node('svg', null, { width:0, height:0, 'aria-hidden':'true' });
  svg.style.cssText = 'position:absolute;left:0;top:0;pointer-events:none;overflow:hidden';
  const filter = node('filter', svg, { id:prefix, 'color-interpolation-filters':'sRGB' });
  function mapImage(pixels, result) {
    ctx.putImageData(pixels,0,0);
    return node('feImage', filter, { result, href:canvas.toDataURL(), preserveAspectRatio:'none' });
  }
  const map = mapImage(field, 'map');
  const displace = node('feDisplacementMap', filter, {
    in:'SourceGraphic', in2:'map', xChannelSelector:'R', yChannelSelector:'G', result:'warped'
  });
  node('feComposite', filter, { in:'warped', in2:'map', operator:'in', result:'inside' });
  node('feComposite', filter, { in:'SourceGraphic', in2:'map', operator:'out', result:'outside' });
  const shine = mapImage(gloss, 'shine');
  const merge = node('feMerge', filter, {});
  for (const name of ['outside','inside','shine']) node('feMergeNode', merge, { in:name });

  const previous = host.style.filter, priority = host.style.getPropertyPriority('filter');
  const base = getComputedStyle(host).filter;
  // WebKit otherwise measures feImage from an ancestor rather than the section.
  const oldTransform = host.style.transform;
  const oldPriority = host.style.getPropertyPriority('transform');
  const ownLayer = getComputedStyle(host).transform==='none';
  if (ownLayer) host.style.transform='translateZ(0)';
  const layer = host.style.transform;
  document.body.appendChild(svg);
  host.style.filter = (base === 'none' ? '' : base+' ') + 'url(#'+prefix+')';
  const initial = host.style.filter;
  let applied = initial;
  const reduced = matchMedia('(prefers-reduced-motion: reduce)');
  let w,h,r,x,y,targetX,targetY,vx=0,vy=0,clock=0,last=0,raf=0;
  let over=false, visible=true, disposed=false;

  function schedule() {
    if (!disposed && visible && w && h && !raf) raf=requestAnimationFrame(draw);
  }
  function resize() {
    w=host.offsetWidth; h=host.offsetHeight;
    if (!w || !h) return;
    r=Math.min(radius,.32*w,.32*h);
    displace.setAttribute('scale',2*r);
    x=targetX=.56*w; y=targetY=.47*h;
    vx=vy=0;
    schedule();
  }
  function draw(now) {
    raf=0;
    if (!visible || disposed || !w || !h) return;
    const dt=last ? Math.min((now-last)/1000,.05) : 1/60;
    last=now;
    const automatic = autoplay && !over && !reduced.matches;
    if (automatic) {
      clock+=dt*Math.PI/6;
      targetX=.5*w+(.46*w-r)*Math.sin(clock);
      targetY=.5*h+(.44*h-r)*Math.sin(2*clock-.5);
    }
    for (let t=0; t<dt; t+=1/120) {
      const step=Math.min(1/120,dt-t);
      vx+=((targetX-x)*440-33*vx)*step;
      vy+=((targetY-y)*440-33*vy)*step;
      x+=vx*step; y+=vy*step;
    }
    const stretch=1+Math.max(-.16,Math.min(.19,(Math.abs(vx)-Math.abs(vy))*.00018));
    const rx=r*1.3*stretch, ry=r*1.3/stretch;
    for (const el of [map,shine]) {
      el.setAttribute('x',x-rx); el.setAttribute('y',y-ry);
      el.setAttribute('width',2*rx); el.setAttribute('height',2*ry);
    }
    // WebKit caches feImage positions until the host's filter list changes.
    if (host.style.filter===applied) {
      applied = applied===initial ? initial+' opacity(1)' : initial;
      host.style.filter = applied;
    }
    if (automatic || Math.hypot(vx,vy,targetX-x,targetY-y)>.08) schedule();
    else last=0;
  }
  function follow(event) {
    if (!event.isPrimary) return;
    const rect=host.getBoundingClientRect();
    if (!rect.width || !rect.height) return;
    over=true;
    targetX=(event.clientX-rect.left)*w/rect.width;
    targetY=(event.clientY-rect.top)*h/rect.height;
    schedule();
  }
  function leave() { over=false; schedule() }
  const sizeObserver=new ResizeObserver(resize);
  sizeObserver.observe(host);
  const visibility=new IntersectionObserver(([entry])=>{
    visible=entry.isIntersecting;
    if (visible) schedule();
  });
  visibility.observe(host);
  const handlers={pointermove:follow, pointerdown:follow, pointerleave:leave, pointercancel:leave,
    pointerup:event=>{ if (event.pointerType!=='mouse') leave() }};
  for (const [name,fn] of Object.entries(handlers)) host.addEventListener(name,fn,{passive:true});
  reduced.addEventListener('change',schedule);
  resize();
  return function destroy() {
    if (disposed) return;
    disposed=true;
    cancelAnimationFrame(raf);
    sizeObserver.disconnect();
    visibility.disconnect();
    for (const [name,fn] of Object.entries(handlers)) host.removeEventListener(name,fn);
    reduced.removeEventListener('change',schedule);
    if (host.style.filter===applied) host.style.setProperty('filter',previous,priority);
    if (ownLayer && host.style.transform===layer) host.style.setProperty('transform',oldTransform,oldPriority);
    svg.remove();
  };
}
