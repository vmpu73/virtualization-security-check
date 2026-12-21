"""내보낸 OVF에 배포 마법사 항목을 넣고 OVA로 묶는다: ovf_props.py <폴더> <결과.ova> <버전>"""
import glob, hashlib, os, re, sys, tarfile
NAME = 'vmware-security-assessment'
PR = [('ip', 'IP 주소/프리픽스 (예: 10.0.0.10/24, 비우면 DHCP)', '네트워크', 0), ('gateway', '게이트웨이', '네트워크', 0), ('dns', 'DNS 서버 (쉼표로 구분)', '네트워크', 0), ('ntp', 'NTP 서버 (쉼표로 구분)', '네트워크', 0), ('hostname', '호스트 이름', '네트워크', 0),
      ('web_password', '웹 관리자 암호 (10자 이상)', '암호', 1), ('os_password', '콘솔 · SSH 계정 secadmin 암호 (10자 이상, 콜론 제외. 첫 로그인에서 변경)', '암호', 1)]
def patch(s, vm, ver, disks):
    """disks: {내보낸 파일 이름: 크기}. 바뀌지 않으면 멈춘다"""
    def one(p, r, t, n=1):
        t, k = re.subn(p, r, t, flags=re.S); assert k == n, (p, k); return t
    s = re.sub(r'<(\w+:)?ProductSection.*?</(\w+:)?ProductSection>\s*', '', s, flags=re.S)
    s = re.sub(r'[ \t]*<Item(?: [^>]*)?>(?:(?!</Item>).)*?<rasd:ResourceType>(?:14|15|20|21)</rasd:ResourceType>.*?</Item>\s*', '', s, flags=re.S)      # 플로피 · CD · 병렬 · 직렬 포트
    s = re.sub(r'<vmw:ExtraConfig[^>]*vmw:key="(guestinfo|nvram|migrate|pciBridge)[^>]*/>\s*', '', s); s = re.sub(r'<File ovf:href="[^"]*\.nvram"[^>]*/>\s*', '', s)
    s = one(r'(<(?:\w+:)?VirtualSystemType>)\s*vmx-\d+\s*(<)', r'\g<1>vmx-14\g<2>', s)
    s = one(r'(<VirtualHardwareSection)([^>]*)>', lambda m: m[1] + re.sub(r'\s+ovf:transport="[^"]*"', '', m[2]) + ' ovf:transport="com.vmware.guestInfo">', s)
    v = re.escape(vm); s = re.sub(r'(ovf:href=")%s([-.])' % v, r'\g<1>%s\g<2>' % NAME, s); s = one(r'(<VirtualSystem\s[^>]*ovf:id=")[^"]*', r'\g<1>' + NAME, s); s = re.sub(r'(<(?:\w+:)?Name>)%s(<)' % v, r'\g<1>%s\g<2>' % NAME, s)
    for f, z in disks.items(): s = one(r'(<File\s[^>]*ovf:href="%s"[^>]*ovf:size=")\d+' % re.escape(f.replace(vm, NAME, 1)), r'\g<1>%d' % z, s)
    ps = cat = ''
    for k, l, c, p in PR:
        if c != cat: ps += '<Category>%s</Category>\n' % c; cat = c
        ps += '<Property ovf:key="%s" ovf:type="string"%s ovf:userConfigurable="true"><Label>%s</Label></Property>\n' % (k, ' ovf:password="true" ovf:qualifiers="MinLen(10)"' if p else ' ovf:value=""', l)
    return one('</VirtualSystem>', '<ProductSection ovf:required="false"><Info>VMware 가상화 보안점검</Info><Product>VMware 가상화 보안점검</Product><Version>%s</Version>\n%s</ProductSection>\n</VirtualSystem>' % (ver, ps), s)
def main():
    d, out, ver = sys.argv[1:4]; f, = glob.glob(d + '/**/*.ovf', recursive=True); d = os.path.dirname(f); vm = os.path.basename(f)[:-4]; V = sorted(glob.glob(d + '/*.vmdk')); assert V, 'vmdk 없음'
    s = patch(open(f, encoding='utf-8').read(), vm, ver, {os.path.basename(p): os.path.getsize(p) for p in V}); o = os.path.join(d, NAME + '.final.ovf'); open(o, 'w', encoding='utf-8').write(s)
    F = [(o, NAME + '.ovf')] + [(p, os.path.basename(p).replace(vm, NAME, 1)) for p in V]; h = lambda p: hashlib.file_digest(open(p, 'rb'), 'sha256').hexdigest(); mf = os.path.join(d, NAME + '.final.mf')
    assert all(re.search('ovf:href="%s"' % re.escape(n), s) for _, n in F[1:]), 'OVF와 디스크 이름이 다름'
    open(mf, 'w').write(''.join('SHA256(%s)= %s\n' % (n, h(p)) for p, n in F)); F.insert(1, (mf, NAME + '.mf'))
    with tarfile.open(out, 'w', format=tarfile.USTAR_FORMAT) as t:
        for p, n in F:
            i = t.gettarinfo(p, n); i.uid = i.gid = 0; i.uname = i.gname = ''; i.mode = 0o644
            with open(p, 'rb') as b: t.addfile(i, b)
    open(out + '.sha256', 'w').write('%s  %s\n' % (h(out), os.path.basename(out))); print(out, os.path.getsize(out) >> 20, 'MB')
if __name__ == '__main__': main()
