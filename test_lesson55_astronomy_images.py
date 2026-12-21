"""No Wikimedia availability required; official archive records and previews."""
import unittest
from unittest.mock import patch
from eagle_teacher import astronomy_images as a

def record(title="Pluto's surface", nasa_id='PIA_fixture', desc='A spacecraft image of the surface.', media='image',url=None):
    return {'data':[{'title':title,'nasa_id':nasa_id,'description':desc,'media_type':media}],
            'links':[{'href':url or 'https://images-assets.nasa.gov/image/'+nasa_id+'/'+nasa_id+'~thumb.jpg','rel':'preview','render':'image'}]}

def payload(*rows):
    return {'collection':{'items':list(rows)}}

class AstronomyImages(unittest.TestCase):
    def test_bilingual_exact_names_not_substring_or_answers(self):
        for local,english in [('Plüton','Pluto'),('Jüpiter','Jupiter'),('Neptün','Neptune'),('Satürn','Saturn'),('Ay','Moon')]:
            self.assertEqual(a.public_alias(local),english)
        self.assertEqual(a.public_alias('Plüton çizgi film'),'')
        self.assertEqual(a.public_alias('Jüpiter ve Satürn'),'')
        self.assertEqual(a.public_alias('bilinmeyen','Proxima Centauri'),'Proxima Centauri')
        self.assertEqual(a.public_alias('bilinmeyen','https://example.test'),'')

    def test_verified_preview_from_exact_archive_metadata(self):
        rows=a.candidates(payload(record()),'Pluto')
        self.assertEqual(len(rows),1)
        self.assertEqual(rows[0]['source'],'https://images.nasa.gov/details/PIA_fixture')
        self.assertEqual(rows[0]['provider'],'NASA Image and Video Library')
        seen=[]
        self.assertEqual(a.research('Pluto',fetch=lambda name:payload(record()),verify=lambda url:seen.append(url) or True),rows)
        self.assertEqual(seen,[rows[0]['url']])

    def test_wrong_entity_artwork_or_event_is_not_photo(self):
        for bad in (record('Neptune surface'),record('Plutonium image'),
                    record('Pluto artist concept'),record('Pluto flyby team'),
                    record('Pluto',desc='An artist’s concept illustration of Pluto.'),
                    record('Pluto',desc='No evidence here'),record(media='video')):
            with self.subTest(bad=bad):
                self.assertEqual(a.candidates(payload(bad),'Pluto'),[])

    def test_preview_host_id_scheme_and_extension_strict(self):
        urls=['http://images-assets.nasa.gov/image/PIA_fixture/PIA_fixture~thumb.jpg',
              'https://images-assets.nasa.gov.evil.test/image/PIA_fixture/PIA_fixture~thumb.jpg',
              'https://images-assets.nasa.gov:444/image/PIA_fixture/PIA_fixture~thumb.jpg',
              'https://images-assets.nasa.gov/image/OTHER/OTHER~thumb.jpg',
              'https://images-assets.nasa.gov/image/PIA_fixture/PIA_fixture~thumb.jpg?x=1',
              'https://images-assets.nasa.gov/image/PIA_fixture/../PIA_fixture~thumb.jpg',
              'https://images-assets.nasa.gov/image/PIA_fixture/PIA_fixture~thumb.svg']
        for url in urls:
            self.assertEqual(a.candidates(payload(record(url=url)),'Pluto'),[],url)
        with patch.object(a,'build_opener') as opener:
            self.assertFalse(a.verify_preview(urls[1]))
            opener.assert_not_called()

    def test_provider_failure_preview_failure_and_bounded_attempts(self):
        def down(*args):raise TimeoutError()
        self.assertEqual(a.research('Pluto',fetch=down),[])
        self.assertEqual(a.research('Pluto',fetch=lambda _:payload(record()),verify=down),[])
        attempts=[]
        rows=[record('Pluto surface '+str(i),nasa_id='PIA_'+str(i)) for i in range(10)]
        self.assertEqual(a.research('Pluto',fetch=lambda _:payload(*rows),verify=lambda url:attempts.append(url) or False),[])
        self.assertEqual(len(attempts),3)
        self.assertEqual(a.research('https://arbitrary.test',fetch=lambda _:self.fail('must not call')),[])

    def test_preview_bytes_must_be_image_not_html(self):
        class Headers:
            def get_content_type(self):return 'image/jpeg'
        class Response:
            status=206;headers=Headers()
            def __enter__(self):return self
            def __exit__(self,*a):pass
            def geturl(self):return url
            def read(self,n):return self.body
        url=record()['links'][0]['href']
        with patch.object(a,'build_opener') as opener:
            r=Response();opener.return_value.open.return_value=r
            r.body=b'\xff\xd8\xfftest';self.assertTrue(a.verify_preview(url))
            r.body=b'<html>error';self.assertFalse(a.verify_preview(url))
            self.assertEqual(opener.return_value.open.call_args.args[0].get_header('Range'),'bytes=0-31')

if __name__=='__main__':unittest.main()
