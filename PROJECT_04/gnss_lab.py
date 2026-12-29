"""雷达课 PROJECT 04。解压后运行 python gnss_lab.py。
复现第02模块的非周期相关，读取第15模块已保存的 BP 图像。测量部分请自行编写。
"""
from pathlib import Path
import csv
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent
DATA, OUT = ROOT/'data', ROOT/'outputs'
MODES = ('Air / backward', 'Air / forward', 'Ground / backward', 'Ground / forward')
TARGETS = [(0,0),(-250,0),(250,0),(0,-250),(0,250)]
INK, TEAL, MUTED = '#19374B', '#007575', '#476273'


def font(n, strong=False):
    for face in (('arialbd.ttf', 'DejaVuSans-Bold.ttf') if strong else ('arial.ttf', 'DejaVuSans.ttf')):
        try:
            return ImageFont.truetype(face,n)
        except OSError:
            pass
    return ImageFont.load_default(size=n)


def correlations():
    """只除以同一个自相关峰，保留互相关与自相关的幅度差。"""
    chips = np.loadtxt(DATA/'ca_chips.csv', delimiter=',', skiprows=1)
    assert chips.shape == (1023,2) and np.isin(chips,[-1,1]).all()
    one,two=chips.T
    r11 = np.correlate(one, one, 'full')
    r12 = np.correlate(one, two, 'full')
    lag = np.arange(1-len(one),len(one))
    return lag,r11/r11.max(),r12/r11.max()


def load_modes():
    """返回 X、Y 坐标和 (4, 201, 201) 线性幅度数组。每幅图均已按各自最大值归一。"""
    with np.load(DATA/'gnss_bp.npz',allow_pickle=False) as d:
        x,y=d['AxisX'],d['AxisY']
        amp=np.stack([d[f'data{i}'] for i in range(1,5)])
    for v in (x,y):
        assert np.array_equal(v,np.arange(-500,501,5))
    assert amp.shape == (4,201,201) and np.isfinite(amp).all() and amp.min()>=0
    assert np.allclose(amp.max(axis=(1,2)),1.)
    return x,y,amp


def table(path,headers,cols):
    with path.open('w', newline='',encoding='utf-8-sig') as f:
        w=csv.writer(f)
        w.writerow(headers)
        w.writerows(zip(*cols))


def color(a):
    """线性幅度伪彩色。仅用于显示，统计请使用 load_modes() 的原数据。"""
    stops=np.array([[15,29,54],[22,69,112],[14,134,153],[102,196,176],[248,208,104],[255,252,218]])
    u=np.clip(a,0,1)*(len(stops)-1)
    i=np.minimum(u.astype(int),len(stops)-2)
    f=(u-i)[...,None]
    return np.uint8((1-f)*stops[i]+f*stops[i+1])


def draw_modes(amp):
    sheet=Image.new('RGB',(1290,1450),'white')
    pen=ImageDraw.Draw(sheet)
    pen.text((64,25),'GNSS-SAR     /     FIVE POINT TARGETS',fill=INK,font=font(35,True))
    pen.text((64,78),'Independent peak normalization      |      Linear amplitude      |      Grid step 5 m',fill=MUTED,font=font(24))
    size=500
    for i,values in enumerate(amp):
        left=98+610*(i%2)
        top=174+625*(i//2)
        pen.text((left,top-28),f'{i+1:02}    {MODES[i]}',anchor='lm',fill=TEAL,font=font(26,True))
        # 原矩阵第 0 行对应 Y = -500 m。图像的上方表示 +Y。
        panel=Image.fromarray(color(values[::-1])).resize((size,size),Image.Resampling.NEAREST)
        sheet.paste(panel,(left,top))
        for u in (-500,-250,0,250,500):
            px=left+(500+u)*(size-1)/1000
            py=top+(500-u)*(size-1)/1000
            pen.text((px,top+size+18),str(u),anchor='mm',font=font(19),fill=MUTED)
            pen.text((left-9,py),str(u),anchor='rm',font=font(19),fill=MUTED)
        pen.text((left+250,top+size+44),'X (m)',anchor='mm',font=font(19,True),fill=INK)
        pen.text((left-68,top+191),'Y',anchor='mm',font=font(20,True),fill=INK)
        pen.text((left-68,top+217),'(m)',anchor='mm',font=font(18),fill=INK)
    stripe=np.linspace(0,1,780)[None,:].repeat(24,axis=0)
    sheet.paste(Image.fromarray(color(stripe)),(255,1395))
    for v in (0,.25,.5,.75,1):
        pen.text((255+779*v,1378),f'{v:g}',anchor='mm',font=font(18),fill=INK)
    sheet.save(OUT/'modes.png')


def draw_correlations(lag,r11,r12):
    sheet=Image.new('RGB',(1460,610),'white')
    pen=ImageDraw.Draw(sheet)
    pen.text((60,28),'GPS C/A     /     LINEAR CORRELATION MAGNITUDE',fill=INK,font=font(33,True))
    pen.text((60,83),'Both curves use the PRN 1 autocorrelation peak as reference.',fill=MUTED,font=font(23))
    for n,(r,label,col) in enumerate(((r11,'PRN 1 vs. PRN 1',TEAL),(r12,'PRN 1 vs. PRN 2','#AC4B24'))):
        x0=85+709*n
        w,h=615,320
        pen.text((x0,158),label,anchor='lm',fill=col,font=font(26,True))
        for v in (0,.25,.5,.75,1):
            y=511-v*h
            pen.line((x0,y,x0+w,y),fill='#CBD7DA',width=1)
            pen.text((x0-11,y),f'{v:g}',anchor='rm',fill=MUTED,font=font(20))
        for j in (-1000,-500,0,500,1000):
            xx=x0+w*(j+1022)/2044
            pen.text((xx,540),str(j),anchor='mm',fill=MUTED,font=font(20))
        pen.line([(float(x0+w*(x+1022)/2044),float(511-h*abs(y))) for x,y in zip(lag,r)],fill=col,width=2)
        pen.text((x0+305,580),'Lag (chips)',anchor='mm',fill=INK,font=font(22,True))
    sheet.save(OUT/'correlations.png')


def main():
    OUT.mkdir(exist_ok=True)
    lag,r11,r12=correlations()
    table(OUT/'correlations.csv',['lag_chips','r11','r12'],[lag,r11,r12])
    draw_correlations(lag,r11,r12)
    x,y,A=load_modes()
    draw_modes(A)
    table(OUT/'x_profiles.csv',['x_m','data1','data2','data3','data4'],
          [x,*A[:,np.flatnonzero(y==0)[0],:]])
    print('已复现 C/A 码线性相关并读取 4 幅 BP 仿真图。网格为 201 x 201，间隔 5 m。')
    print('图和数据表保存在',OUT)
    # 以下由你完成，也可另写 analysis.py 并导入 correlations 和 load_modes。
    # 1. 计算两条相关曲线的最大绝对值之比，解释共同归一的用意。
    # 2. 用 X、Y 的物理坐标找出中心窗口，统计二维和两条剖面的阈上样点。
    # 3. 叠绘同平台前、后向剖面。注意图像像素的上下方向和矩阵存储顺序。


if __name__ == '__main__':
    main()
