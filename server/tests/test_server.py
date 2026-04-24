from rabbitmq_server.server import work
import unittest

class TestWorkFunction(unittest.IsolatedAsyncioTestCase):
    async def test_without_delay(self):
        result = await work(5)
        self.assertEqual(result, 10)
    
    async def test_with_delay(self):
        result = await work(3, 0.9)
        self.assertEqual(result, 6)
    
    async def test_with_zero(self):
        result = await work(0)
        self.assertEqual(result, 0)
    
    async def test_with_negative(self):
        result = await work(-5)
        self.assertEqual(result, -10)
