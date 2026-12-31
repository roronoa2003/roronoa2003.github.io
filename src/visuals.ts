// Every look number worth tuning, in one place. Safe ranges are in the comments.
export const VISUALS={
 bloom:{threshold:1.25,strength:.16,radius:.6}, // 1.0-1.6, .05-.20, .4-.9
 ao:{radius:.8,intensity:2.4},                  // .3-1.0 m, 1.5-3.5
 lens:{vignette:.15,grain:1/200,aniso:8},       // .08-.15, 1/400-1/120, 4-16
 figure:{albedo:.84,relief:1.05,weave:.55,threads:430,pores:.15,scatter:.14}, // .75-1, .8-1.4, 0-1, 300-600 per metre, 0-.25, 0-.25
 motion:{turn:17,hipsStanding:.70,hipsAttack:.85,stance:.50}, // rad/s, rad, rad, 0 = deep crouch to 1 = upright
};
/** debug views, chosen from the panel behind the backquote key */
export const VIEWS=['Final','Lighting only','Surface colour','Normals','Roughness','Occlusion','Depth','Reflections only','Fog only'] as const;
export const DBG=`if(uDbg>.5){vec3 q=gl_FragColor.rgb;if(uDbg<1.5)q=(reflectedLight.directDiffuse+reflectedLight.indirectDiffuse)/max(diffuseColor.rgb,vec3(.02))*.4;else if(uDbg<2.5)q=diffuseColor.rgb;else if(uDbg<3.5)q=pow(normal*.5+.5,vec3(2.2));else if(uDbg<4.5)q=vec3(roughnessFactor*roughnessFactor);else if(uDbg>6.5&&uDbg<7.5)q=reflectedLight.directSpecular+reflectedLight.indirectSpecular;else if(uDbg>7.5)q=heightFog(vec3(0.),vWP);gl_FragColor=vec4(q,1.);}`;
export const FX15={probes:true,localReflections:true,privateShadow:true,taa:true,skin:true,lens:true,clouds:true,faces:true,ocean:true,half:true,reduceFlash:false};
