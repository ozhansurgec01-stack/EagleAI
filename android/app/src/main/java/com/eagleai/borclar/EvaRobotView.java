package com.eagleai.borclar;

import android.content.Context;
import android.graphics.*;
import android.view.View;
import android.os.SystemClock;

public class EvaRobotView extends View {

    private final Paint p = new Paint(3);
    private final Path wave = new Path();
    private String state = "idle";
    private final long start = SystemClock.uptimeMillis();

    public EvaRobotView(Context c) {
        super(c);
    }

    public void setState(String s) {
        state = s;
        invalidate();
    }

    private void color(int c, int alpha) {
        p.setShader(null);
        p.setStyle(Paint.Style.FILL);
        p.setColor(c);
        p.setAlpha(alpha);
    }

    @Override
    protected void onDraw(Canvas c) {
        super.onDraw(c);

        float t = (SystemClock.uptimeMillis()-start)/1000f;
        float scale = Math.min(getWidth(),getHeight())/400f;

        boolean speaking = state.equals("speaking");
        boolean thinking = state.equals("thinking");
        boolean listening = state.equals("listening");

        int neon = Color.rgb(50,160,255);

        if (thinking) neon = Color.rgb(170,90,255);
        if (listening) neon = Color.rgb(0,255,190);
        if (speaking) neon = Color.rgb(70,210,255);

        float power = speaking ? 1f :
            listening ? 0.65f : thinking ? 0.45f : 0.18f;

        float pulse = 1f + power*0.055f*
            (float)Math.sin(t*5);

        c.save();
        c.translate(getWidth()/2f,getHeight()/2f);
        c.scale(scale,scale);

        // Dis atmosfer
        color(neon,255);
        p.setShader(new RadialGradient(
            0,0,190,
            new int[]{
                Color.argb(75,Color.red(neon),
                    Color.green(neon),Color.blue(neon)),
                Color.TRANSPARENT
            },null,Shader.TileMode.CLAMP));

        c.drawCircle(0,0,190,p);

        // Yorunge halkalari
        for(int i=0;i<5;i++) {
            c.save();
            c.rotate(t*(i%2==0?12:-9)+i*36);

            color(neon,45+i*22);
            p.setStyle(Paint.Style.STROKE);
            p.setStrokeWidth(i==4?2.5f:1f);

            float r=133+i*9;

            c.drawArc(-r,-r*0.82f,r,r*0.82f,
                i*35,220,false,p);

            c.restore();
        }

        // Enerji cekirdegi
        c.save();
        c.scale(pulse,pulse);

        color(neon,255);
        p.setShader(new RadialGradient(
            -28,-35,155,
            new int[]{
                Color.rgb(180,235,255),
                neon,
                Color.rgb(20,35,95),
                Color.rgb(4,10,25),
                Color.TRANSPARENT
            },
            new float[]{0f,0.16f,0.45f,0.78f,1f},
            Shader.TileMode.CLAMP));

        c.drawCircle(0,0,155,p);

        // Akiskan enerji dalgalari
        for(int k=0;k<12;k++) {
            wave.reset();

            for(int j=0;j<=180;j++) {
                double a=j*Math.PI/90;

                float r=82+k*2.8f+
                    (float)Math.sin(a*5+t*2+k*0.45)
                    *(4+power*12)+
                    (float)Math.cos(a*9-t*1.5+k)
                    *(2+power*5);

                float x=(float)Math.cos(a)*r;
                float y=(float)Math.sin(a)*r;

                if(j==0) wave.moveTo(x,y);
                else wave.lineTo(x,y);
            }

            wave.close();
            color(neon,35+k*12);
            p.setStyle(Paint.Style.STROKE);
            p.setStrokeWidth(1.1f);
            c.drawPath(wave,p);
        }

        // Ic isik
        color(Color.WHITE,255);
        p.setShader(new RadialGradient(
            -12,-15,65,
            new int[]{
                Color.argb(220,220,245,255),
                Color.argb(60,80,180,255),
                Color.TRANSPARENT
            },null,Shader.TileMode.CLAMP));

        c.drawCircle(-12,-15,65,p);

        c.restore();

        // Yorungedeki isik parcaciklari
        for(int i=0;i<90;i++) {
            double a=i*2.39996+t*(0.12+(i%5)*0.04);
            float r=112+(i%23)*2.8f;

            float x=(float)Math.cos(a)*r;
            float y=(float)Math.sin(a)*r*0.88f;

            int alpha=70+(int)(80*
                Math.abs(Math.sin(t*2+i)));

            color(i%7==0?Color.WHITE:neon,alpha);

            c.drawCircle(x,y,i%7==0?2.1f:1.1f,p);
        }

        // Minimal marka
        color(Color.WHITE,235);
        p.setTextAlign(Paint.Align.CENTER);
        p.setTypeface(Typeface.create(
            "sans-serif-light",Typeface.NORMAL));
        p.setTextSize(27);
        c.drawText("E V A",0,172,p);

        color(neon,180);
        p.setTextSize(10);
        c.drawText("N E U R A L   C O R E",0,190,p);

        c.restore();

        if(isShown()) postInvalidateDelayed(33);
    }
}
