# usage: bash chk.sh <take.mp4> <out.jpg>  -> wide frame strip + Hana/Sota mouth sheets at 4 fps (numbers = quarter-seconds)
f=$1; o=$2
ffmpeg -v error -y -i $f -vf "fps=1,scale=135:-1,tile=8x1" -frames:v 1 /tmp/w.jpg
for who in h s; do x=$([ $who = h ] && echo 250 || echo 610); ffmpeg -v error -y -i $f -vf "fps=4,crop=220:150:$x:1040,scale=135:-1,drawtext=text='%{eif\:t*4\:d}':x=3:y=3:fontsize=14:fontcolor=yellow,tile=16x2" -frames:v 1 /tmp/$who.jpg; done
ffmpeg -v error -y -i /tmp/h.jpg -i /tmp/s.jpg -filter_complex vstack /tmp/hs.jpg
ffmpeg -v error -y -i /tmp/w.jpg -vf "pad=2160:ih" /tmp/w2.jpg
ffmpeg -v error -y -i /tmp/w2.jpg -i /tmp/hs.jpg -filter_complex "[0]scale=2160:-1[a];[a][1]vstack" $o
echo -n "speech: "; ffmpeg -i $f -vn -af "highpass=f=300,lowpass=f=3000,silencedetect=n=-30dB:d=0.3" -f null - 2>&1 | grep -oE "silence_(start|end): [0-9.]+" | sed 's/silence_//' | tr '\n' ' '; echo
