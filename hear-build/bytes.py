"""bytes.py N K FILE_LIST OUT : where each half second starts in Rabbi Be'eri's MP3 files, in bytes. Worker N of K (the workflow uses 4).
The files have a changing bit rate, so a browser can't jump to a time exactly. With these the site asks for only the bytes of one verse.
Per file: r = seconds in 20 frames, n = the file's size, b = the byte where every 20th frame starts (the first number, then the steps)."""
import sys,json,os,subprocess,urllib.parse
BR={3:[0,32,40,48,56,64,80,96,112,128,160,192,224,256,320],2:[0,8,16,24,32,40,48,56,64,80,96,112,128,144,160]};SR={3:[44100,48000,32000],2:[22050,24000,16000],0:[11025,12000,8000]}
def frames(d):
    i=0
    if d[:3]==b'ID3':i=10+((d[6]<<21)|(d[7]<<14)|(d[8]<<7)|d[9])
    o=[]
    while i+4<=len(d):
        if d[i]!=255 or d[i+1]&0xe0!=0xe0:i+=1;continue
        v=(d[i+1]>>3)&3;l=(d[i+1]>>1)&3;b=d[i+2]>>4;s=(d[i+2]>>2)&3
        if v==1 or l!=1 or b in(0,15) or s==3:i+=1;continue
        k=BR[3 if v==3 else 2][b];r=SR[v][s];n=(144 if v==3 else 72)*k*1000//r+((d[i+2]>>1)&1)
        o.append((i,k,(1152 if v==3 else 576)/r));i+=n
    return o
if __name__=='__main__':
    N,K,L,O=int(sys.argv[1]),int(sys.argv[2]),sys.argv[3],sys.argv[4];os.makedirs(O,exist_ok=True);R={}
    for i,l in enumerate(open(L)):
        if i%K!=N:continue
        _,item,name=l.rstrip('\n').split('\t')
        d=subprocess.run(['curl','-s','-f','-m','300','--retry','4','https://archive.org/cors/'+item+'/'+urllib.parse.quote(name)],capture_output=True).stdout
        F=frames(d)
        if len(F)<50 or len({x[2] for x in F})!=1:print('ODD',name,len(d),len(F),{x[2] for x in F},flush=True)
        if not F:continue
        p=[x[0] for x in F[::20]]+[len(d)];R[name]={'r':round(20*F[0][2],7),'n':len(d),'b':[p[0]]+[b-a for a,b in zip(p,p[1:])]}
    json.dump(R,open(f'{O}/bytes-{N}.json','w'),separators=(',',':'));print(len(R),'files')
