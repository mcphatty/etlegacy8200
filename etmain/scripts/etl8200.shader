// etl8200: shaders of the christmas vibe, see src/cgame/cg_christmas.c

// strings of lights on trees and supply cabinets, the two halves blink alternately
models/etl8200/lights_a
{
	cull disable
	{
		map models/etl8200/lights.tga
		rgbGen wave sin 0.65 0.35 0 0.7
	}
}

models/etl8200/lights_b
{
	cull disable
	{
		map models/etl8200/lights.tga
		rgbGen wave sin 0.65 0.35 0.5 0.7
	}
}

// confetti and snow, color and fading by vertex
etl8200/confetti
{
	cull disable
	{
		map $whiteimage
		blendFunc GL_SRC_ALPHA GL_ONE_MINUS_SRC_ALPHA
		rgbGen vertex
		alphaGen vertex
	}
}

// green explosion of grenades and satchels: the stock sprites (pak0) like explode1anim, tinted
explode1green1
{
	cull none
	nofog
	nomipmaps
	nopicmip
	{
		map sprites/explode1/spr000.tga
		blendFunc GL_SRC_ALPHA GL_ONE_MINUS_SRC_ALPHA
		rgbGen const ( 0.35 0.95 0.35 )
		alphaGen vertex
	}
}
explode1green2
{
	cull none
	nofog
	nomipmaps
	nopicmip
	{
		map sprites/explode1/spr001.tga
		blendFunc GL_SRC_ALPHA GL_ONE_MINUS_SRC_ALPHA
		rgbGen const ( 0.35 0.95 0.35 )
		alphaGen vertex
	}
}
explode1green3
{
	cull none
	nofog
	nomipmaps
	nopicmip
	{
		map sprites/explode1/spr002.tga
		blendFunc GL_SRC_ALPHA GL_ONE_MINUS_SRC_ALPHA
		rgbGen const ( 0.35 0.95 0.35 )
		alphaGen vertex
	}
}
explode1green4
{
	cull none
	nofog
	nomipmaps
	nopicmip
	{
		map sprites/explode1/spr003.tga
		blendFunc GL_SRC_ALPHA GL_ONE_MINUS_SRC_ALPHA
		rgbGen const ( 0.35 0.95 0.35 )
		alphaGen vertex
	}
}
explode1green5
{
	cull none
	nofog
	nomipmaps
	nopicmip
	{
		map sprites/explode1/spr004.tga
		blendFunc GL_SRC_ALPHA GL_ONE_MINUS_SRC_ALPHA
		rgbGen const ( 0.35 0.95 0.35 )
		alphaGen vertex
	}
}
explode1green6
{
	cull none
	nofog
	nomipmaps
	nopicmip
	{
		map sprites/explode1/spr005.tga
		blendFunc GL_SRC_ALPHA GL_ONE_MINUS_SRC_ALPHA
		rgbGen const ( 0.35 0.95 0.35 )
		alphaGen vertex
	}
}
explode1green7
{
	cull none
	nofog
	nomipmaps
	nopicmip
	{
		map sprites/explode1/spr006.tga
		blendFunc GL_SRC_ALPHA GL_ONE_MINUS_SRC_ALPHA
		rgbGen const ( 0.35 0.95 0.35 )
		alphaGen vertex
	}
}
explode1green8
{
	cull none
	nofog
	nomipmaps
	nopicmip
	{
		map sprites/explode1/spr007.tga
		blendFunc GL_SRC_ALPHA GL_ONE_MINUS_SRC_ALPHA
		rgbGen const ( 0.35 0.95 0.35 )
		alphaGen vertex
	}
}
explode1green9
{
	cull none
	nofog
	nomipmaps
	nopicmip
	{
		map sprites/explode1/spr008.tga
		blendFunc GL_SRC_ALPHA GL_ONE_MINUS_SRC_ALPHA
		rgbGen const ( 0.35 0.95 0.35 )
		alphaGen vertex
	}
}
explode1green10
{
	cull none
	nofog
	nomipmaps
	nopicmip
	{
		map sprites/explode1/spr009.tga
		blendFunc GL_SRC_ALPHA GL_ONE_MINUS_SRC_ALPHA
		rgbGen const ( 0.35 0.95 0.35 )
		alphaGen vertex
	}
}
explode1green11
{
	cull none
	nofog
	nomipmaps
	nopicmip
	{
		map sprites/explode1/spr010.tga
		blendFunc GL_SRC_ALPHA GL_ONE_MINUS_SRC_ALPHA
		rgbGen const ( 0.35 0.95 0.35 )
		alphaGen vertex
	}
}
explode1green12
{
	cull none
	nofog
	nomipmaps
	nopicmip
	{
		map sprites/explode1/spr011.tga
		blendFunc GL_SRC_ALPHA GL_ONE_MINUS_SRC_ALPHA
		rgbGen const ( 0.35 0.95 0.35 )
		alphaGen vertex
	}
}
explode1green13
{
	cull none
	nofog
	nomipmaps
	nopicmip
	{
		map sprites/explode1/spr012.tga
		blendFunc GL_SRC_ALPHA GL_ONE_MINUS_SRC_ALPHA
		rgbGen const ( 0.35 0.95 0.35 )
		alphaGen vertex
	}
}
explode1green14
{
	cull none
	nofog
	nomipmaps
	nopicmip
	{
		map sprites/explode1/spr013.tga
		blendFunc GL_SRC_ALPHA GL_ONE_MINUS_SRC_ALPHA
		rgbGen const ( 0.35 0.95 0.35 )
		alphaGen vertex
	}
}
explode1green15
{
	cull none
	nofog
	nomipmaps
	nopicmip
	{
		map sprites/explode1/spr014.tga
		blendFunc GL_SRC_ALPHA GL_ONE_MINUS_SRC_ALPHA
		rgbGen const ( 0.35 0.95 0.35 )
		alphaGen vertex
	}
}
explode1green16
{
	cull none
	nofog
	nomipmaps
	nopicmip
	{
		map sprites/explode1/spr015.tga
		blendFunc GL_SRC_ALPHA GL_ONE_MINUS_SRC_ALPHA
		rgbGen const ( 0.35 0.95 0.35 )
		alphaGen vertex
	}
}
explode1green17
{
	cull none
	nofog
	nomipmaps
	nopicmip
	{
		map sprites/explode1/spr016.tga
		blendFunc GL_SRC_ALPHA GL_ONE_MINUS_SRC_ALPHA
		rgbGen const ( 0.35 0.95 0.35 )
		alphaGen vertex
	}
}
explode1green18
{
	cull none
	nofog
	nomipmaps
	nopicmip
	{
		map sprites/explode1/spr017.tga
		blendFunc GL_SRC_ALPHA GL_ONE_MINUS_SRC_ALPHA
		rgbGen const ( 0.35 0.95 0.35 )
		alphaGen vertex
	}
}
explode1green19
{
	cull none
	nofog
	nomipmaps
	nopicmip
	{
		map sprites/explode1/spr018.tga
		blendFunc GL_SRC_ALPHA GL_ONE_MINUS_SRC_ALPHA
		rgbGen const ( 0.35 0.95 0.35 )
		alphaGen vertex
	}
}
explode1green20
{
	cull none
	nofog
	nomipmaps
	nopicmip
	{
		map sprites/explode1/spr019.tga
		blendFunc GL_SRC_ALPHA GL_ONE_MINUS_SRC_ALPHA
		rgbGen const ( 0.35 0.95 0.35 )
		alphaGen vertex
	}
}
explode1green21
{
	cull none
	nofog
	nomipmaps
	nopicmip
	{
		map sprites/explode1/spr020.tga
		blendFunc GL_SRC_ALPHA GL_ONE_MINUS_SRC_ALPHA
		rgbGen const ( 0.35 0.95 0.35 )
		alphaGen vertex
	}
}
explode1green22
{
	cull none
	nofog
	nomipmaps
	nopicmip
	{
		map sprites/explode1/spr021.tga
		blendFunc GL_SRC_ALPHA GL_ONE_MINUS_SRC_ALPHA
		rgbGen const ( 0.35 0.95 0.35 )
		alphaGen vertex
	}
}
explode1green23
{
	cull none
	nofog
	nomipmaps
	nopicmip
	{
		map sprites/explode1/spr022.tga
		blendFunc GL_SRC_ALPHA GL_ONE_MINUS_SRC_ALPHA
		rgbGen const ( 0.35 0.95 0.35 )
		alphaGen vertex
	}
}
