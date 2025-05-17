import { Button } from '../../ui-old/button'
import { Input } from '../../ui-old/input'

export function HeroForm() {
  return (
    <form className="mt-8 sm:mt-10">
      <div className="group relative p-2 sm:rounded-xl sm:border sm:border-gray-400 sm:focus-within:border-gray-900 sm:focus-within:ring-1 sm:focus-within:ring-gray-900">
        <Input
          type="email"
          placeholder="Enter email address"
          className="block w-full border-none bg-transparent px-4 py-4 text-gray-900 placeholder-gray-900 focus:ring-0"
          required
        />
        <div className="mt-4 sm:absolute sm:inset-y-0 sm:right-0 sm:mt-0 sm:flex sm:items-center sm:pr-2">
          <Button type="submit" className="w-full sm:w-auto">
            Get Free Card
          </Button>
        </div>
      </div>
    </form>
  )
}
