'use client';
import React, { useEffect, useRef } from 'react';

import { mountLiquidDrop } from './liquid-drop.js';

export default function LiquidDrop({ children, radius = 90, autoplay = true, ...attrs }) {
  const host = useRef(null);
  useEffect(() => mountLiquidDrop(host.current, { radius, autoplay }), [radius, autoplay]);
  return <div {...attrs} ref={host}>{children}</div>;
}
